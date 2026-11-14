/** 预警提醒页：类别统计、阈值解析、证据曲线。纯函数，不引用其它 service。 */

import type { EChartsOption } from 'echarts';

import type { Reminder, ReminderDetailResponse } from '@/types/api';

export const CATEGORY_ORDER = ['water', 'environment', 'growth_stage', 'device', 'data_quality'] as const;

export const STAGE_NAMES: Record<string, string> = {
  pre_transplant: '插秧前',
  recovering: '返青期',
  tillering: '分蘖期',
  mid_season_drying: '晒田',
  jointing_booting: '拔节孕穗期',
  heading_flowering: '抽穗扬花期',
  grain_filling: '灌浆结实期',
  maturity: '成熟期',
};
const LEVEL_RANK: Record<string, number> = { info: 0, attention: 1, warning: 2, critical: 3 };
const AXIS_LABEL = { color: '#6B706B', fontSize: 11 };

export interface CategoryStat {
  category: (typeof CATEGORY_ORDER)[number];
  total: number;
  worstLevel: string | null;
}

export function categoryStats(items: Reminder[]): CategoryStat[] {
  return CATEGORY_ORDER.map((category) => {
    const matched = items.filter((item) => item.category === category);
    const worst = matched.reduce<string | null>(
      (current, item) => (current === null || LEVEL_RANK[item.level] > LEVEL_RANK[current] ? item.level : current),
      null,
    );
    return { category, total: matched.length, worstLevel: worst };
  });
}

/** 列表排序：级别高的在前，同级别按触发时间倒序。 */
export function sortReminders(items: Reminder[]): Reminder[] {
  return [...items].sort((a, b) =>
    (LEVEL_RANK[b.level] ?? 0) - (LEVEL_RANK[a.level] ?? 0) || b.triggered_at.localeCompare(a.triggered_at),
  );
}

/** 从"≥ 2 cm（拔节孕穗期下限）"这类文字中取出阈值数字，用于证据图画阈值线。 */
export function parseThresholdValue(text: string | null | undefined): number | null {
  if (!text) return null;
  const match = /(-?\d+(?:\.\d+)?)/.exec(text.replace('−', '-'));
  return match ? Number(match[1]) : null;
}

export function formatDuration(reminder: Pick<Reminder, 'triggered_at' | 'resolved_at'>): string {
  if (!reminder.resolved_at) return '未解除';
  const hours = Math.round((Date.parse(reminder.resolved_at) - Date.parse(reminder.triggered_at)) / 3_600_000);
  return hours >= 48 ? `${Math.round(hours / 24)} 天` : `${hours} 小时`;
}

export function buildEvidenceOption(detail: ReminderDetailResponse | undefined): EChartsOption {
  const readings = detail?.evidence_readings ?? [];
  const threshold = parseThresholdValue(detail?.reminder.threshold);
  const unit = readings[0]?.unit ?? '';
  return {
    animation: false,
    grid: { left: 40, right: 12, top: 18, bottom: 26 },
    tooltip: { trigger: 'axis', valueFormatter: (value) => (value === null || value === undefined ? '--' : `${value} ${unit}`) },
    xAxis: {
      type: 'category',
      data: readings.map((reading) => reading.observed_time.slice(5, 16).replace('T', ' ')),
      axisLabel: { ...AXIS_LABEL, formatter: (value: string) => value.slice(6) },
      axisTick: { show: false },
    },
    yAxis: { type: 'value', scale: true, name: unit, nameTextStyle: AXIS_LABEL, axisLabel: AXIS_LABEL, splitLine: { lineStyle: { color: '#ECEBE6' } } },
    series: [{
      type: 'line',
      symbolSize: 4,
      data: readings.map((reading) => reading.value),
      lineStyle: { color: '#2B7FB8', width: 2 },
      itemStyle: { color: '#2B7FB8' },
      markLine: threshold === null ? undefined : {
        symbol: 'none',
        silent: true,
        label: { formatter: `阈值 ${threshold}`, color: '#EA580C', fontSize: 11, position: 'insideEndTop' },
        lineStyle: { color: '#EA580C', type: 'dashed' },
        data: [{ yAxis: threshold }],
      },
    }],
  };
}
