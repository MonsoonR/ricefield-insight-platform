/** 驾驶舱图表配置：水位 + 目标带、气温 + 降水。纯函数，便于测试。 */

import type { EChartsOption } from 'echarts';

import type { MetricSeries } from '@/types/api';

const AXIS_LABEL = { color: '#566760', fontSize: 11 };
const SPLIT_LINE = { lineStyle: { color: '#E4EAE5' } };
const WATER = '#2B7FB8';
const BAND = 'rgba(43, 127, 184, 0.14)';

function numeric(value: unknown): number | null {
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

function cursorLine(currentDate: string | undefined) {
  return currentDate
    ? {
        symbol: 'none',
        silent: true,
        label: { show: false },
        lineStyle: { color: '#263C32', width: 1.5, type: 'solid' as const },
        data: [{ xAxis: currentDate }],
      }
    : undefined;
}

export function buildWaterLevelOption(series: MetricSeries | undefined, currentDate?: string, compact = false): EChartsOption {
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
    legend: compact ? undefined : { top: 0, right: 8, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11, color: '#566760' }, data: ['田面水位', '目标区间'] },
    xAxis: {
      type: 'category',
      data: dates,
      boundaryGap: false,
      axisLabel: compact ? { show: false } : { ...AXIS_LABEL, formatter: (value: string) => value.slice(5) },
      axisLine: { lineStyle: { color: '#DCE5DF' } },
      axisTick: { show: false },
    },
    yAxis: {
      type: 'value',
      name: compact ? undefined : 'cm',
      nameTextStyle: AXIS_LABEL,
      axisLabel: AXIS_LABEL,
      splitLine: SPLIT_LINE,
    },
    series: [
      { name: '目标下限', type: 'line', data: lower, stack: 'band', symbol: 'none', lineStyle: { opacity: 0 }, silent: true, tooltip: { show: false } },
      { name: '目标区间', type: 'line', data: width, stack: 'band', symbol: 'none', lineStyle: { opacity: 0 }, areaStyle: { color: BAND }, silent: true, tooltip: { show: false } },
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
          label: { show: !compact, formatter: '田面', color: '#6B7B72', fontSize: 10 },
          lineStyle: { color: '#8A6A3F', type: 'dashed', width: 1 },
          data: [{ yAxis: 0 }, ...(cursorLine(currentDate)?.data ?? [])],
        },
      },
    ],
  };
}

export function buildWeatherOption(series: MetricSeries[], currentDate?: string): EChartsOption {
  const temperature = series.find((item) => item.metric_code === 'air_temperature');
  const rainfall = series.find((item) => item.metric_code === 'rainfall');
  const dates = (temperature ?? rainfall)?.points.map((point) => point.observed_at) ?? [];
  return {
    animation: false,
    grid: { left: 36, right: 36, top: 26, bottom: 24 },
    tooltip: { trigger: 'axis' },
    legend: { top: 0, right: 8, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11, color: '#566760' }, data: ['日均气温', '降水'] },
    xAxis: {
      type: 'category',
      data: dates,
      axisLabel: { ...AXIS_LABEL, formatter: (value: string) => value.slice(5) },
      axisLine: { lineStyle: { color: '#DCE5DF' } },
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
          label: { formatter: '17 °C 冷害线', color: '#3B7BBF', fontSize: 10, position: 'insideEndTop' },
          lineStyle: { color: '#3B7BBF', type: 'dashed', width: 1 },
          data: [{ yAxis: 17 }, ...(cursorLine(currentDate)?.data ?? [])],
        },
      },
    ],
  };
}
