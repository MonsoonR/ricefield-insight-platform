/** 地块画像：生育进度图（有效积温 + 生育期色块 + 预计抽穗 / 成熟）。 */

import type { EChartsOption } from 'echarts';

import type { GrowthStagesResponse } from '@/types/api';

const AXIS_LABEL = { color: '#566760', fontSize: 11 };

/** 与 services/playback.ts 的 STAGE_COLORS 一致（测试中校验）。 */
export const GROWTH_STAGE_COLORS: Record<string, string> = {
  pre_transplant: '#D8DED9',
  recovering: '#B7D7A8',
  tillering: '#7FBF7F',
  jointing_booting: '#3F9B6B',
  heading_flowering: '#D4A72C',
  grain_filling: '#C99A2E',
  maturity: '#B8862B',
};

export function buildGrowthProgressOption(data: GrowthStagesResponse | undefined, currentDate?: string): EChartsOption {
  const points = data?.accumulated_temperature ?? [];
  const dates = points.map((point) => point.date);
  const last = dates[dates.length - 1];
  const areas = (data?.records ?? []).map((record) => [
    {
      name: record.stage_name,
      xAxis: record.start_date,
      itemStyle: { color: `${GROWTH_STAGE_COLORS[record.stage_code] ?? '#D8DED9'}55` },
      label: { color: '#263C32', fontSize: 11, position: 'insideTop' as const },
    },
    { xAxis: record.end_date && dates.includes(record.end_date) ? record.end_date : last },
  ]);
  const markers = [
    data?.expected_heading_date ? { name: '预计抽穗', xAxis: data.expected_heading_date } : null,
    data?.expected_maturity_date ? { name: '预计成熟', xAxis: data.expected_maturity_date } : null,
    currentDate && dates.includes(currentDate)
      ? { name: '当前', xAxis: currentDate, lineStyle: { color: '#263C32', type: 'solid' as const } }
      : null,
  ].filter(Boolean);
  return {
    animation: false,
    grid: { left: 48, right: 24, top: 30, bottom: 26 },
    tooltip: { trigger: 'axis', valueFormatter: (value) => `${value} °C·d` },
    xAxis: {
      type: 'category',
      data: dates,
      boundaryGap: false,
      axisLabel: { ...AXIS_LABEL, formatter: (value: string) => value.slice(5) },
      axisTick: { show: false },
    },
    yAxis: { type: 'value', name: '°C·d', nameTextStyle: AXIS_LABEL, axisLabel: AXIS_LABEL, splitLine: { lineStyle: { color: '#E4EAE5' } } },
    series: [
      {
        name: '有效积温',
        type: 'line',
        symbol: 'none',
        data: points.map((point) => point.value),
        lineStyle: { color: '#247452', width: 2 },
        markArea: { silent: true, data: areas as never },
        markLine: {
          symbol: 'none',
          silent: true,
          label: { formatter: '{b}', color: '#7A5A12', fontSize: 11 },
          lineStyle: { color: '#C99A2E', type: 'dashed' },
          data: markers as never,
        },
      },
    ],
  };
}
