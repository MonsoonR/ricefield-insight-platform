/** 指标对比页：区域统计、与均值差值、趋势叠加图、排行图。纯函数，不引用其它 service。 */

import type { EChartsOption, LineSeriesOption } from 'echarts';

import type { MetricCompareItem, NumberRange, TrendCompareResponse } from '@/types/api';

export interface RankedRow extends MetricCompareItem {
  numeric: number | null;
  diff: number | null;
}

export interface RegionStat {
  region: string;
  count: number;
  mean: number | null;
  min: { value: number; plot: string } | null;
  max: { value: number; plot: string } | null;
}

const PALETTE = ['#247452', '#2B7FB8', '#C99A2E', '#D9622B', '#1F9D8B', '#7C3AED', '#8A6A3F', '#6B7280'];
const AXIS_LABEL = { color: '#566760', fontSize: 11 };

function toNumber(value: unknown): number | null {
  if (typeof value === 'number' && Number.isFinite(value)) return value;
  if (typeof value === 'string' && value.trim() !== '' && Number.isFinite(Number(value))) return Number(value);
  return null;
}

function round(value: number, digits = 2): number {
  return Number(value.toFixed(digits));
}

export function withDeviation(items: MetricCompareItem[]): RankedRow[] {
  const numbers = items.map((item) => toNumber(item.value)).filter((value): value is number => value !== null);
  const mean = numbers.length ? numbers.reduce((sum, value) => sum + value, 0) / numbers.length : null;
  return items.map((item) => {
    const numeric = toNumber(item.value);
    return { ...item, numeric, diff: numeric !== null && mean !== null ? round(numeric - mean) : null };
  });
}

export function regionStats(items: MetricCompareItem[]): RegionStat[] {
  const groups = new Map<string, MetricCompareItem[]>();
  items.forEach((item) => {
    const key = item.region ?? '未分区';
    groups.set(key, [...(groups.get(key) ?? []), item]);
  });
  // 按码点排序，"试验一区"在"试验二区"之前（拼音排序会颠倒）。
  return [...groups.entries()].sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0)).map(([region, rows]) => {
    const valued = rows
      .map((row) => ({ value: toNumber(row.value), plot: row.plot_code }))
      .filter((row): row is { value: number; plot: string } => row.value !== null);
    if (!valued.length) return { region, count: rows.length, mean: null, min: null, max: null };
    const sorted = [...valued].sort((a, b) => a.value - b.value);
    return {
      region,
      count: rows.length,
      mean: round(valued.reduce((sum, row) => sum + row.value, 0) / valued.length),
      min: sorted[0],
      max: sorted[sorted.length - 1],
    };
  });
}

type TrendPoint = TrendCompareResponse['items'][number]['series']['points'][number];

/** 日粒度用日期作键；小时粒度用"YYYY-MM-DD HH:mm"作键（时间取观测时刻的本地写法，不做时区换算）。 */
function pointKey(point: TrendPoint, hourly: boolean): string {
  return hourly && point.observed_time ? point.observed_time.slice(0, 16).replace('T', ' ') : point.observed_at;
}

export function buildTrendCompareOption(
  data: TrendCompareResponse | undefined,
  highlightPlotId?: string,
  currentDate?: string,
): EChartsOption {
  const items = data?.items ?? [];
  const hourly = data?.granularity === 'hour';
  // 各地块时间点取并集：离线地块缺的时刻留空，避免曲线错位。
  const keys = [...new Set(items.flatMap((item) => item.series.points.map((point) => pointKey(point, hourly))))].sort();
  const dayKeys = currentDate ? keys.filter((key) => key.startsWith(currentDate)) : [];
  // 日粒度画当前日期竖线，小时粒度给当天加底色。
  const cursorLine: LineSeriesOption['markLine'] = !hourly && dayKeys.length
    ? { symbol: 'none', silent: true, label: { show: false }, lineStyle: { color: '#263C32', type: 'solid' }, data: [{ xAxis: currentDate }] }
    : undefined;
  const cursorArea: LineSeriesOption['markArea'] = hourly && dayKeys.length
    ? { silent: true, itemStyle: { color: 'rgba(38, 60, 50, 0.08)' }, data: [[{ xAxis: dayKeys[0] }, { xAxis: dayKeys[dayKeys.length - 1] }]] }
    : undefined;
  return {
    animation: false,
    color: PALETTE,
    grid: { left: 46, right: 18, top: 46, bottom: 28 },
    tooltip: { trigger: 'axis' },
    legend: { top: 0, type: 'scroll', textStyle: { fontSize: 11, color: '#566760' }, itemWidth: 14, itemHeight: 8 },
    xAxis: {
      type: 'category',
      data: keys,
      boundaryGap: false,
      axisLabel: { ...AXIS_LABEL, formatter: (value: string) => value.slice(5) },
      axisTick: { show: false },
    },
    yAxis: { type: 'value', name: data?.unit ?? '', scale: true, nameTextStyle: AXIS_LABEL, axisLabel: AXIS_LABEL, splitLine: { lineStyle: { color: '#E4EAE5' } } },
    series: items.map((item, index): LineSeriesOption => {
      const dimmed = Boolean(highlightPlotId) && item.plot_id !== highlightPlotId;
      const values = new Map(item.series.points.map((point) => [pointKey(point, hourly), toNumber(point.value)]));
      return {
        name: item.plot_code,
        type: 'line',
        symbol: 'none',
        connectNulls: false,
        data: keys.map((key) => values.get(key) ?? null),
        lineStyle: { width: dimmed ? 1.2 : hourly ? 1.6 : 2.4, opacity: dimmed ? 0.35 : 1, color: PALETTE[index % PALETTE.length] },
        z: dimmed ? 1 : 3,
        markLine: index === 0 ? cursorLine : undefined,
        markArea: index === 0 ? cursorArea : undefined,
      };
    }),
  };
}

export function buildRankingOption(rows: RankedRow[], mode: 'value' | 'deviation', scaleHint?: NumberRange | null, unit = ''): EChartsOption {
  const sorted = [...rows].sort((a, b) => (b.numeric ?? -Infinity) - (a.numeric ?? -Infinity));
  const values = sorted.map((row) => (mode === 'value' ? row.numeric : row.diff));
  return {
    animation: false,
    grid: { left: 46, right: 18, top: 16, bottom: 28 },
    tooltip: { trigger: 'axis', valueFormatter: (value) => (value === null || value === undefined ? '--' : `${value} ${unit}`) },
    xAxis: { type: 'category', data: sorted.map((row) => row.plot_code), axisLabel: AXIS_LABEL, axisTick: { show: false } },
    yAxis: {
      type: 'value',
      name: mode === 'value' ? unit : `与均值差（${unit}）`,
      nameTextStyle: AXIS_LABEL,
      axisLabel: AXIS_LABEL,
      splitLine: { lineStyle: { color: '#E4EAE5' } },
      min: mode === 'value' ? scaleHint?.min : undefined,
      max: mode === 'value' ? scaleHint?.max : undefined,
    },
    series: [{
      type: 'bar',
      barMaxWidth: 26,
      data: sorted.map((row, index) => ({
        value: values[index],
        itemStyle: {
          color: row.quality_flag !== 'normal' ? '#EA580C' : (values[index] ?? 0) < 0 && mode === 'deviation' ? '#C99A2E' : '#247452',
          borderRadius: [3, 3, 0, 0],
        },
      })),
      markLine: mode === 'deviation'
        ? { symbol: 'none', silent: true, label: { show: false }, lineStyle: { color: '#8A6A3F' }, data: [{ yAxis: 0 }] }
        : undefined,
    }],
  };
}
