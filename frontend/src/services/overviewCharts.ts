/** 驾驶舱图表配置：水位 + 目标带、气温 + 降水。纯函数，便于测试。 */

import type { EChartsOption } from 'echarts';

import type { FarmEvent, MetricSeries } from '@/types/api';

/** 水分管理相关的农事事件在水位图上的标记。 */
export const EVENT_MARKERS: Record<string, { symbol: string; color: string; label: string }> = {
  irrigation: { symbol: 'triangle', color: '#2B7FB8', label: '复水' },
  drainage: { symbol: 'path://M0,0 L10,0 L5,10 Z', color: '#8A6A3F', label: '排水' },
  deep_water_protection: { symbol: 'diamond', color: '#3B7BBF', label: '深水护胎' },
  mid_season_drying: { symbol: 'rect', color: '#C99A2E', label: '晒田' },
  final_drainage: { symbol: 'rect', color: '#8A6A3F', label: '断水落干' },
  ridge_repair: { symbol: 'pin', color: '#247452', label: '田埂修补' },
  sensor_maintenance: { symbol: 'pin', color: '#6B7280', label: '设备维护' },
};

const AXIS_LABEL = { color: '#6B706B', fontSize: 11 };
const SPLIT_LINE = { lineStyle: { color: '#ECEBE6' } };
const WATER = '#2B7FB8';
const BAND = 'rgba(43, 127, 184, 0.14)';

function numeric(value: unknown): number | null {
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

/** 当前日期竖线：自带样式且不显示文字，避免继承参考线的标签（之前会被误标成"田面""冷害线"）。 */
function cursorItem(currentDate: string | undefined) {
  return currentDate
    ? [{ xAxis: currentDate, label: { show: false }, lineStyle: { color: '#263C32', width: 1.5, type: 'solid' as const } }]
    : [];
}

/** showLegend=false 用于高度不足 160 px 的小图（改进思路 D：小图由标题说明图例）。 */
export function buildWaterLevelOption(series: MetricSeries | undefined, currentDate?: string, compact = false, showLegend = true): EChartsOption {
  const points = series?.points ?? [];
  const dates = points.map((point) => point.observed_at);
  const bandByDate = new Map((series?.target_band ?? []).map((band) => [band.date, band]));
  const lower = dates.map((date) => bandByDate.get(date)?.min ?? null);
  const width = dates.map((date) => {
    const band = bandByDate.get(date);
    return band ? band.max - band.min : null;
  });
  return {
    animation: false,
    grid: compact ? { left: 30, right: 8, top: 8, bottom: 18 } : { left: 40, right: 16, top: 26, bottom: 24 },
    tooltip: compact ? undefined : {
      trigger: 'axis',
      valueFormatter: (value) => (value === null || value === undefined ? '--' : `${Number(value).toFixed(1)} cm`),
    },
    legend: compact || !showLegend ? undefined : { top: 0, right: 8, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11, color: '#6B706B' }, data: ['田面水位', '目标区间'] },
    xAxis: {
      type: 'category',
      data: dates,
      boundaryGap: false,
      axisLabel: compact ? { show: false } : { ...AXIS_LABEL, formatter: (value: string) => value.slice(5) },
      axisLine: { lineStyle: { color: '#DEDCD5' } },
      axisTick: { show: false },
    },
    yAxis: {
      type: 'value',
      name: compact ? undefined : 'cm',
      nameTextStyle: AXIS_LABEL,
      // 小图高度只有 50 px 左右：只留两档刻度，避免 5 个刻度挤成一团。
      splitNumber: compact ? 2 : undefined,
      axisLabel: compact ? { ...AXIS_LABEL, fontSize: 9 } : AXIS_LABEL,
      splitLine: SPLIT_LINE,
    },
    series: [
      // stackStrategy 'all'：下限为负（晒田、灌浆、成熟期）时也与区间宽度叠在一起；默认 samesign 会把正负值分开叠，带子被画到 0 以上。
      { name: '目标下限', type: 'line', data: lower, stack: 'band', stackStrategy: 'all', symbol: 'none', lineStyle: { opacity: 0 }, silent: true, tooltip: { show: false } },
      // itemStyle 决定图例色块，与浅蓝目标带一致（否则主题会给它分配调色板里的橙色）。
      { name: '目标区间', type: 'line', data: width, stack: 'band', stackStrategy: 'all', symbol: 'none', lineStyle: { opacity: 0 }, itemStyle: { color: 'rgba(43, 127, 184, 0.35)' }, areaStyle: { color: BAND }, silent: true, tooltip: { show: false } },
      {
        name: '田面水位',
        type: 'line',
        data: points.map((point) => numeric(point.value)),
        connectNulls: false,
        symbol: compact ? 'none' : 'circle',
        symbolSize: 4,
        lineStyle: { color: WATER, width: 2 },
        itemStyle: { color: WATER },
        markLine: {
          symbol: 'none',
          silent: true,
          label: { show: false },
          lineStyle: { color: '#8A6A3F', type: 'dashed', width: 1 },
          // 田面标签放在线的左端内侧，不会被右边界截断。
          data: [
            { yAxis: 0, label: { show: !compact, formatter: '田面 0 cm', position: 'insideStartTop', color: '#8A6A3F', fontSize: 10 } },
            ...cursorItem(currentDate),
          ],
        },
      },
    ],
  };
}

/** 水位 + 目标带 + 复水 / 排水 / 晒田等农事标记（地块画像使用）。 */
export function buildWaterManagementOption(series: MetricSeries | undefined, events: FarmEvent[], currentDate?: string): EChartsOption {
  const base = buildWaterLevelOption(series, currentDate);
  const dates = new Set(series?.points.map((point) => point.observed_at) ?? []);
  const values = new Map(series?.points.map((point) => [point.observed_at, point.value]) ?? []);
  const markPoints = events
    .filter((event) => EVENT_MARKERS[event.event_type] && dates.has(event.started_at.slice(0, 10)))
    .map((event) => {
      const day = event.started_at.slice(0, 10);
      const marker = EVENT_MARKERS[event.event_type];
      const value = values.get(day);
      return {
        name: marker.label,
        coord: [day, typeof value === 'number' ? value : 0],
        symbol: marker.symbol,
        symbolSize: 11,
        itemStyle: { color: marker.color },
        label: { show: false },
      };
    });
  const lineSeries = (base.series as Array<Record<string, unknown>>)[2];
  lineSeries.markPoint = { data: markPoints };
  return base;
}

export function buildWeatherOption(series: MetricSeries[], currentDate?: string, showLegend = true): EChartsOption {
  const temperature = series.find((item) => item.metric_code === 'air_temperature');
  const rainfall = series.find((item) => item.metric_code === 'rainfall');
  const dates = (temperature ?? rainfall)?.points.map((point) => point.observed_at) ?? [];
  return {
    animation: false,
    grid: { left: 36, right: 36, top: 26, bottom: 24 },
    tooltip: { trigger: 'axis' },
    // 图例居中，避开两侧纵轴的单位名。
    legend: showLegend ? { top: 0, left: 'center', itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11, color: '#6B706B' }, data: ['日均气温', '降水'] } : undefined,
    xAxis: {
      type: 'category',
      data: dates,
      axisLabel: { ...AXIS_LABEL, formatter: (value: string) => value.slice(5) },
      axisLine: { lineStyle: { color: '#DEDCD5' } },
      axisTick: { show: false },
    },
    yAxis: [
      { type: 'value', name: '°C', nameTextStyle: AXIS_LABEL, axisLabel: AXIS_LABEL, splitLine: SPLIT_LINE, scale: true },
      { type: 'value', name: 'mm', nameTextStyle: AXIS_LABEL, axisLabel: AXIS_LABEL, splitLine: { show: false } },
    ],
    series: [
      {
        name: '降水',
        type: 'bar',
        yAxisIndex: 1,
        barMaxWidth: 8,
        itemStyle: { color: '#8CC3DF' },
        data: rainfall?.points.map((point) => numeric(point.value)) ?? [],
      },
      {
        name: '日均气温',
        type: 'line',
        symbol: 'none',
        lineStyle: { color: '#D9622B', width: 2 },
        itemStyle: { color: '#D9622B' },
        data: temperature?.points.map((point) => numeric(point.value)) ?? [],
        markLine: {
          symbol: 'none',
          silent: true,
          label: { show: false },
          lineStyle: { color: '#3B7BBF', type: 'dashed', width: 1 },
          data: [
            { yAxis: 17, label: { show: true, formatter: '17 °C 冷害线', position: 'insideStartTop', color: '#3B7BBF', fontSize: 10 } },
            ...cursorItem(currentDate),
          ],
        },
      },
    ],
  };
}

/**
 * 通用单指标折线（地块画像"其他指标"、地图孪生非水位指标共用），参考元素与水位图同一套画法：
 * 浅色带为读数合理范围（不代表农艺目标），深色竖线为当前日期，缺失值断开不补 0。
 */
export function buildMetricLineOption(
  series: MetricSeries | undefined,
  options: { currentDate?: string; normalRange?: { min?: number | null; max?: number | null } | null; color?: string } = {},
): EChartsOption {
  const points = series?.points ?? [];
  const dates = points.map((point) => point.observed_at);
  const color = options.color ?? '#2E8B57';
  const range = options.normalRange;
  const hasRange = range?.min != null && range?.max != null;
  return {
    animation: false,
    grid: { left: 44, right: 16, top: 26, bottom: 24 },
    tooltip: {
      trigger: 'axis',
      valueFormatter: (value) => (value === null || value === undefined ? '--' : `${value} ${series?.unit ?? ''}`),
    },
    xAxis: {
      type: 'category',
      data: dates,
      boundaryGap: false,
      axisLabel: { ...AXIS_LABEL, formatter: (value: string) => value.slice(5) },
      axisLine: { lineStyle: { color: '#DEDCD5' } },
      axisTick: { show: false },
    },
    yAxis: { type: 'value', name: series?.unit ?? '', scale: true, nameTextStyle: AXIS_LABEL, axisLabel: AXIS_LABEL, splitLine: SPLIT_LINE },
    series: [{
      name: series?.metric_name ?? '指标',
      type: 'line',
      data: points.map((point) => numeric(point.value)),
      connectNulls: false,
      symbol: points.length > 40 ? 'none' : 'circle',
      symbolSize: 4,
      lineStyle: { color, width: 2 },
      itemStyle: { color },
      markArea: hasRange
        ? {
            silent: true,
            itemStyle: { color: 'rgba(46, 139, 87, 0.06)' },
            label: { show: false },
            data: [[{ yAxis: range?.min ?? 0 }, { yAxis: range?.max ?? 0 }]],
          }
        : undefined,
      markLine: dates.length ? { symbol: 'none', silent: true, label: { show: false }, data: cursorItem(options.currentDate) } : undefined,
    }],
  };
}