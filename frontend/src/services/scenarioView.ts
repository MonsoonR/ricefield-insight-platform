/**
 * 情景推演页（WP14）的图表与汇总：纯函数，便于测试。
 *
 * 两种策略固定配色：常规淹灌 = 蓝（水多），干湿交替 = 橙。阶段阴影只画干湿交替的管理阶段，
 * 因为常规淹灌全程是同一种"淹灌"规则（深水护胎与断水两者相同）。
 */

import type { EChartsOption, LineSeriesOption } from 'echarts';

type MarkAreaData = NonNullable<NonNullable<LineSeriesOption['markArea']>['data']>;

import type { IrrigationScenarioResponse, IrrigationStrategyCode, IrrigationTotals, PlotIrrigationResult } from '@/types/api';

export const STRATEGY_COLORS: Record<IrrigationStrategyCode, string> = {
  continuous_flooding: '#2B7FB8',
  awd: '#D9622B',
};

export const STRATEGY_SHORT: Record<IrrigationStrategyCode, string> = {
  continuous_flooding: '常规淹灌',
  awd: '干湿交替',
};

/** 干湿交替各管理阶段的底色；awd（自然落干）与插秧前不着色。 */
export const PHASE_COLORS: Record<string, string> = {
  shallow: 'rgba(43, 127, 184, 0.09)',
  mid_season_drying: 'rgba(201, 154, 46, 0.14)',
  deep_water: 'rgba(142, 91, 181, 0.12)',
  final_drainage: 'rgba(107, 112, 107, 0.10)',
};

const AXIS_LABEL = { color: '#6B706B', fontSize: 11 };
const HOUR_MS = 3600 * 1000;
const DAY_MS = 24 * HOUR_MS;

/** 负数用真正的减号（−），与全站数字写法一致。 */
export function signedCm(value: number): string {
  return value < 0 ? `−${Math.abs(value)} cm` : ` cm`;
}

function round(value: number, digits = 1): number {
  const factor = 10 ** digits;
  return Math.round(value * factor) / factor;
}

/** 'YYYY-MM-DD' 按 UTC+8 当天 0 点取时间戳（场景时区）。 */
export function dayStart(date: string): number {
  return Date.parse(`${date}T00:00:00+08:00`);
}

export function strategyName(data: IrrigationScenarioResponse | undefined, code: IrrigationStrategyCode): string {
  return data?.strategies.find((item) => item.code === code)?.name ?? STRATEGY_SHORT[code];
}

export function totalsOf(list: IrrigationTotals[] | undefined, code: IrrigationStrategyCode): IrrigationTotals | undefined {
  return list?.find((item) => item.strategy_code === code);
}

/** start + i × step 展开为 [时间戳, 水位]。 */
export function levelPoints(start: string, stepHours: number, values: number[]): Array<[number, number]> {
  const origin = Date.parse(start);
  return values.map((value, index) => [origin + index * stepHours * HOUR_MS, value]);
}

export function formatVolume(m3: number | undefined): string {
  if (m3 === undefined) return '--';
  return m3 >= 10000 ? `${round(m3 / 10000, 2)} 万 m³` : `${Math.round(m3).toLocaleString('zh-CN')} m³`;
}

/** 小时数换算成"约 n 天"，不足一天写小时。 */
export function formatHours(hours: number | undefined): string {
  if (hours === undefined) return '--';
  if (hours === 0) return '0';
  return hours < 24 ? `${hours} 小时` : `约 ${round(hours / 24)} 天`;
}

export interface ScenarioKpi {
  label: string;
  value: string;
  note: string;
  tone: 'blue' | 'orange' | 'green' | 'red';
}

export function scenarioKpis(data: IrrigationScenarioResponse | undefined): ScenarioKpi[] {
  if (!data) return [];
  const flooding = totalsOf(data.field, 'continuous_flooding');
  const awd = totalsOf(data.field, 'awd');
  if (!flooding || !awd) return [];
  const saving = data.saving;
  const stress = awd.root_stress_hours;
  return [
    {
      label: '常规淹灌 · 全季灌水',
      value: formatVolume(flooding.irrigation_m3),
      note: `折合 ${flooding.irrigation_mm} mm · ${flooding.irrigation_count} 次（8 块田合计）`,
      tone: 'blue',
    },
    {
      label: `干湿交替 · 全季灌水（落干 −${data.awd_threshold_cm} cm）`,
      value: formatVolume(awd.irrigation_m3),
      note: `折合 ${awd.irrigation_mm} mm · ${awd.irrigation_count} 次（8 块田合计）`,
      tone: 'orange',
    },
    {
      label: '节水量',
      value: saving.irrigation_percent === null ? '--' : `${saving.irrigation_percent}%`,
      note: `少灌 ${formatVolume(saving.irrigation_m3)}（${saving.irrigation_mm} mm）${saving.irrigation_count > 0 ? `，少 ${saving.irrigation_count} 次` : saving.irrigation_count < 0 ? `，多 ${-saving.irrigation_count} 次` : ''}`,
      tone: 'green',
    },
    {
      label: '敏感期根层缺水风险',
      value: stress === 0 ? '无' : `${stress} 小时`,
      note: stress === 0
        ? `拔节孕穗、抽穗扬花期水位均未低于 ${signedCm(data.root_stress_level_cm)}`
        : `8 块田累计；敏感期水位低于 ${signedCm(data.root_stress_level_cm)}`,
      tone: stress === 0 ? 'green' : 'red',
    },
  ];
}

/** 阶段段落按策略过滤，可选只保留需要着色的阶段。 */
export function awdPhaseAreas(data: IrrigationScenarioResponse | undefined) {
  return (data?.phases ?? [])
    .filter((phase) => phase.strategy_code === 'awd' && PHASE_COLORS[phase.code])
    .map((phase) => ({
      name: phase.name,
      code: phase.code,
      start: dayStart(phase.start_date),
      end: dayStart(phase.end_date) + DAY_MS,
      days: Math.round((dayStart(phase.end_date) - dayStart(phase.start_date)) / DAY_MS) + 1,
    }));
}

export function buildScenarioLevelOption(data: IrrigationScenarioResponse | undefined): EChartsOption {
  if (!data) return {};
  const { series } = data;
  const areas = awdPhaseAreas(data);
  const lines = series.levels.map((item, index) => ({
    name: strategyName(data, item.strategy_code),
    type: 'line' as const,
    showSymbol: false,
    sampling: 'lttb' as const,
    z: item.strategy_code === 'awd' ? 3 : 2,
    data: levelPoints(series.start, series.step_hours, item.values),
    lineStyle: { width: item.strategy_code === 'awd' ? 1.6 : 1.4, color: STRATEGY_COLORS[item.strategy_code] },
    itemStyle: { color: STRATEGY_COLORS[item.strategy_code] },
    ...(index === 0
      ? {
          markArea: {
            silent: true,
            data: areas.map((area) => [
              // 阶段名称写在图下方的图例里，图内不放文字，窄屏也不重叠。
              { name: area.name, xAxis: area.start, itemStyle: { color: PHASE_COLORS[area.code] }, label: { show: false } },
              { xAxis: area.end },
            ]) as MarkAreaData,
          },
          markLine: {
            silent: true,
            symbol: 'none',
            lineStyle: { type: 'dashed' as const, width: 1 },
            data: [
              { yAxis: 0, lineStyle: { color: '#6B706B' }, label: { formatter: '田面', position: 'insideStartTop' as const } },
              {
                yAxis: -data.awd_threshold_cm,
                lineStyle: { color: STRATEGY_COLORS.awd },
                label: { formatter: `干湿交替复水线 −${data.awd_threshold_cm} cm`, position: 'insideStartBottom' as const },
              },
              ...(data.awd_threshold_cm !== -data.root_stress_level_cm
                ? [{
                    yAxis: data.root_stress_level_cm,
                    lineStyle: { color: '#C0392B' },
                    label: { formatter: `根层缺水风险线 ${signedCm(data.root_stress_level_cm)}`, position: 'insideEndTop' as const },
                  }]
                : []),
            ],
          },
        }
      : {}),
  }));
  const rain = {
    name: '日降水 mm',
    type: 'bar' as const,
    yAxisIndex: 1,
    barWidth: 3,
    itemStyle: { color: 'rgba(23, 162, 184, 0.55)', borderRadius: 0 },
    data: data.daily.filter((day) => day.rainfall_mm > 0).map((day) => [dayStart(day.date) + 12 * HOUR_MS, day.rainfall_mm]),
  };
  return {
    animation: false,
    grid: { left: 48, right: 48, top: 36, bottom: 64 },
    legend: { top: 0, right: 0, data: [...lines.map((line) => line.name), '日降水 mm'] },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'line' },
      valueFormatter: (value) => (typeof value === 'number' ? `${value}` : String(value)),
    },
    xAxis: { type: 'time', axisLabel: { ...AXIS_LABEL, formatter: '{MM}-{dd}', hideOverlap: true } },
    yAxis: [
      { type: 'value', name: '水位 cm', axisLabel: AXIS_LABEL, min: -30, max: 20, interval: 10 },
      // 降水轴倒置画在顶部；轴名会与图例或时间轴标签重叠，单位改写在图例名里。
      { type: 'value', axisLabel: AXIS_LABEL, inverse: true, min: 0, max: 150, interval: 50, splitLine: { show: false } },
    ],
    dataZoom: [
      // 长页面里滚轮留给页面滚动，按住 Ctrl 才缩放时间轴。
      { type: 'inside', filterMode: 'none', zoomOnMouseWheel: 'ctrl', moveOnMouseWheel: false },
      { type: 'slider', height: 18, bottom: 8, filterMode: 'none', labelFormatter: (value: number) => new Date(value + 8 * HOUR_MS).toISOString().slice(5, 10) },
    ],
    series: [...lines, rain],
  };
}

export function buildCumulativeOption(data: IrrigationScenarioResponse | undefined): EChartsOption {
  if (!data) return {};
  const codes: IrrigationStrategyCode[] = ['continuous_flooding', 'awd'];
  return {
    animation: false,
    grid: { left: 56, right: 72, top: 30, bottom: 28 },
    legend: { top: 0, right: 0 },
    tooltip: { trigger: 'axis', valueFormatter: (value) => `${Math.round(Number(value)).toLocaleString('zh-CN')} m³` },
    xAxis: { type: 'time', axisLabel: { ...AXIS_LABEL, formatter: '{MM}-{dd}', hideOverlap: true } },
    yAxis: { type: 'value', name: 'm³', axisLabel: AXIS_LABEL },
    series: codes.map((code) => ({
      name: strategyName(data, code),
      type: 'line' as const,
      step: 'end' as const,
      showSymbol: false,
      lineStyle: { width: 2, color: STRATEGY_COLORS[code] },
      itemStyle: { color: STRATEGY_COLORS[code] },
      endLabel: {
        show: true,
        formatter: (params: { value?: unknown }) => formatVolume((params.value as [number, number])[1]),
        color: STRATEGY_COLORS[code],
        fontSize: 11,
      },
      data: data.daily.map((day) => [dayStart(day.date) + DAY_MS - 1, day.cumulative_irrigation_m3[code] ?? 0]),
    })),
  };
}

/** 水量平衡分项（全场面积加权水深，mm）：左侧为来水，右侧为去向。 */
export const BALANCE_ITEMS: Array<{ key: keyof IrrigationTotals; label: string }> = [
  { key: 'irrigation_mm', label: '灌水' },
  { key: 'rainfall_mm', label: '降水' },
  { key: 'evapotranspiration_mm', label: '蒸散' },
  { key: 'percolation_mm', label: '渗漏' },
  { key: 'drainage_mm', label: '排水' },
];

export function buildBalanceOption(data: IrrigationScenarioResponse | undefined): EChartsOption {
  if (!data) return {};
  const codes: IrrigationStrategyCode[] = ['continuous_flooding', 'awd'];
  return {
    animation: false,
    grid: { left: 44, right: 16, top: 30, bottom: 24 },
    legend: { top: 0, right: 0 },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, valueFormatter: (value) => `${value} mm` },
    xAxis: { type: 'category', data: BALANCE_ITEMS.map((item) => item.label), axisLabel: AXIS_LABEL },
    yAxis: { type: 'value', name: 'mm', axisLabel: AXIS_LABEL },
    series: codes.map((code) => ({
      name: strategyName(data, code),
      type: 'bar' as const,
      barMaxWidth: 22,
      itemStyle: { color: STRATEGY_COLORS[code] },
      label: { show: true, position: 'top' as const, fontSize: 10, color: '#6B706B', formatter: (params: { value?: unknown }) => `${Math.round(Number(params.value))}` },
      data: BALANCE_ITEMS.map((item) => Number(totalsOf(data.field, code)?.[item.key] ?? 0)),
    })),
  };
}

export interface ScenarioPlotRow {
  plotId: string;
  plotCode: string;
  region: string;
  areaMu: number;
  floodingMm: number;
  floodingCount: number;
  awdMm: number;
  awdCount: number;
  savingPercent: number | null;
  stressHours: number;
}

export function plotRows(plots: PlotIrrigationResult[] | undefined): ScenarioPlotRow[] {
  return (plots ?? []).map((plot) => {
    const flooding = totalsOf(plot.results, 'continuous_flooding');
    const awd = totalsOf(plot.results, 'awd');
    return {
      plotId: plot.plot_id,
      plotCode: plot.plot_code,
      region: plot.region ?? '--',
      areaMu: plot.area_mu,
      floodingMm: flooding?.irrigation_mm ?? 0,
      floodingCount: flooding?.irrigation_count ?? 0,
      awdMm: awd?.irrigation_mm ?? 0,
      awdCount: awd?.irrigation_count ?? 0,
      savingPercent: plot.saving.irrigation_percent,
      stressHours: awd?.root_stress_hours ?? 0,
    };
  });
}
