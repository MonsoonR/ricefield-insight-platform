/**
 * 地图孪生的着色方式：数值 / 相对目标 / 较前一天 / 较 7 天前。纯函数，便于测试。
 *
 * 驾驶舱回答"现在怎么样"，地图孪生做空间对比：同一时刻各地块相对目标的偏离、一段时间内的变化。
 * 重新着色时只改 fill_color 与地图标签用的 value（带单位的文字），原始读数放在 raw_value。
 */

import type { MapFeatureCollection, MapFeatureProperties, MapLegend } from '@/types/api';

export type MapColorMode = 'value' | 'target' | 'change1' | 'change7';

export const COLOR_MODE_OPTIONS: Array<{ value: MapColorMode; label: string; hint: string }> = [
  { value: 'value', label: '数值', hint: '按当日读数着色' },
  { value: 'target', label: '相对目标', hint: '只看田面水位：偏离当日目标区间多少，在目标内为浅绿' },
  { value: 'change1', label: '较前一天', hint: '当日值减前一天的值' },
  { value: 'change7', label: '较 7 天前', hint: '当日值减 7 天前的值' },
];

const NO_DATA = '#CFD6D1';
const IN_TARGET = '#D6E8D4';
/** 低于目标偏棕、高于目标偏蓝，与水位色阶同一套语义。 */
const TARGET_STOPS: Array<[number, string]> = [[-10, '#8A6A3F'], [-3, '#D9C9A3'], [0, IN_TARGET], [3, '#8CC3DF'], [10, '#2B7FB8']];
const WATER_CHANGE = ['#8A6A3F', '#D9C9A3', '#F1EFE6', '#8CC3DF', '#2B7FB8'];
const GENERIC_CHANGE = ['#3B7BBF', '#BFD3E6', '#F1EFE6', '#F0B48F', '#D9622B'];

type Properties = MapFeatureProperties & { raw_value?: number | string | null };

function numeric(value: unknown): number | null {
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

function round1(value: number): number {
  return Math.round(value * 10) / 10;
}

function signed(value: number, unit: string): string {
  const text = round1(value) === 0 ? '0' : `${value > 0 ? '+' : '−'}${Math.abs(round1(value))}`;
  return `${text}${unit ? ` ${unit}` : ''}`;
}

function mix(start: string, end: string, ratio: number): string {
  const a = [1, 3, 5].map((index) => parseInt(start.slice(index, index + 2), 16));
  const b = [1, 3, 5].map((index) => parseInt(end.slice(index, index + 2), 16));
  return `#${a.map((x, i) => Math.round(x + (b[i] - x) * ratio).toString(16).padStart(2, '0')).join('').toUpperCase()}`;
}

export function colorAt(value: number | null, stops: Array<[number, string]>): string {
  if (value === null) return NO_DATA;
  if (value <= stops[0][0]) return stops[0][1];
  const last = stops[stops.length - 1];
  if (value >= last[0]) return last[1];
  for (let index = 0; index < stops.length - 1; index += 1) {
    const [v0, c0] = stops[index];
    const [v1, c1] = stops[index + 1];
    if (value >= v0 && value <= v1) return mix(c0, c1, v1 > v0 ? (value - v0) / (v1 - v0) : 0);
  }
  return last[1];
}

/** 当日值偏离目标区间多少：低于下限为负、高于上限为正、在区间内为 0；缺值或无目标返回 null。 */
export function targetDeviation(properties: Pick<MapFeatureProperties, 'value' | 'target_min' | 'target_max'>): number | null {
  const value = numeric(properties.value);
  const { target_min: min, target_max: max } = properties;
  if (value === null || min == null || max == null) return null;
  if (value < min) return round1(value - min);
  if (value > max) return round1(value - max);
  return 0;
}

/** 变化量色阶：按最大绝对变化对称取刻度，至少 ±1，保证 0 落在中间的中性色。 */
export function changeStops(deltas: Array<number | null>, isWater: boolean): Array<[number, string]> {
  const span = Math.max(1, ...deltas.filter((item): item is number => item !== null).map((item) => Math.ceil(Math.abs(item))));
  const colors = isWater ? WATER_CHANGE : GENERIC_CHANGE;
  return colors.map((color, index) => [round1(-span + (span * 2 * index) / (colors.length - 1)), color]);
}

function legendFor(base: MapLegend | null, stops: Array<[number, string]>, unit: string): MapLegend {
  return {
    ...(base ?? { missing_color: NO_DATA, outlier_color: '#D9622B', error_color: '#C0532B' }),
    type: 'continuous',
    unit,
    min: stops[0][0],
    max: stops[stops.length - 1][0],
    color_stops: stops,
    no_data_color: NO_DATA,
  } as MapLegend;
}

export interface RecolorResult {
  collection: MapFeatureCollection;
  legend: MapLegend | null;
  legendTitle: string;
  /** 地图标签已自带单位时传空字符串。 */
  valueUnit: string | null;
}

/**
 * 按着色方式重新给地块上色。
 * previous：变化模式下对比日的图层（同一指标），按 plot_id 对齐；缺失时该地块为无数据。
 */
export function recolorFeatures(
  collection: MapFeatureCollection,
  mode: MapColorMode,
  options: { legend: MapLegend | null; metricName: string; unit: string; metricCode?: string; previous?: MapFeatureCollection | null },
): RecolorResult {
  if (mode === 'value') {
    return { collection, legend: options.legend, legendTitle: options.metricName, valueUnit: options.unit };
  }
  const unit = options.unit ?? '';
  if (mode === 'target') {
    const features = collection.features.map((feature) => {
      const deviation = targetDeviation(feature.properties);
      const properties: Properties = {
        ...feature.properties,
        raw_value: feature.properties.value,
        value: deviation === null ? null : deviation === 0 ? '在目标内' : `${deviation < 0 ? '偏低' : '偏高'} ${Math.abs(deviation)} ${unit}`.trim(),
        fill_color: deviation === 0 ? IN_TARGET : colorAt(deviation, TARGET_STOPS),
      };
      return { ...feature, properties };
    });
    return {
      collection: { ...collection, features },
      legend: legendFor(options.legend, TARGET_STOPS, unit),
      legendTitle: `${options.metricName} · 相对目标`,
      valueUnit: '',
    };
  }
  const previousById = new Map((options.previous?.features ?? []).map((feature) => [feature.properties.plot_id, numeric(feature.properties.value)]));
  const deltas = collection.features.map((feature) => {
    const now = numeric(feature.properties.value);
    const before = previousById.get(feature.properties.plot_id) ?? null;
    return now === null || before === null ? null : round1(now - before);
  });
  const stops = changeStops(deltas, options.metricCode === 'water_level');
  const features = collection.features.map((feature, index) => {
    const delta = deltas[index];
    const properties: Properties = {
      ...feature.properties,
      raw_value: feature.properties.value,
      value: delta === null ? null : signed(delta, unit),
      fill_color: colorAt(delta, stops),
    };
    return { ...feature, properties };
  });
  return {
    collection: { ...collection, features },
    legend: legendFor(options.legend, stops, unit),
    legendTitle: `${options.metricName} · ${mode === 'change1' ? '较前一天' : '较 7 天前'}`,
    valueUnit: '',
  };
}

/** 着色依据的数值（用于"最高 / 最低"摘要）：数值模式取读数，相对目标取偏离，变化模式取差值。 */
export function modeValue(properties: Properties, mode: MapColorMode, previous?: MapFeatureCollection | null): number | null {
  const raw = numeric(properties.raw_value ?? properties.value);
  if (mode === 'value') return raw;
  if (mode === 'target') return targetDeviation({ ...properties, value: raw });
  const before = numeric(previous?.features.find((feature) => feature.properties.plot_id === properties.plot_id)?.properties.value);
  return raw === null || before === null ? null : round1(raw - before);
}

/** 当前着色下数值最高、最低的地块（相对目标模式按偏离绝对值找"偏离最大"）。 */
export function extremes(
  collection: MapFeatureCollection,
  mode: MapColorMode,
  previous?: MapFeatureCollection | null,
): { high?: { code: string; value: number }; low?: { code: string; value: number } } {
  const items = collection.features
    .map((feature) => ({ code: feature.properties.plot_code ?? '', value: modeValue(feature.properties as Properties, mode, previous) }))
    .filter((item): item is { code: string; value: number } => item.value !== null);
  if (!items.length) return {};
  if (mode === 'target') {
    const worst = [...items].sort((a, b) => Math.abs(b.value) - Math.abs(a.value))[0];
    return worst.value === 0 ? {} : { high: worst };
  }
  const sorted = [...items].sort((a, b) => b.value - a.value);
  return { high: sorted[0], low: sorted[sorted.length - 1] };
}

/** 往前数 n 天，日期不在季内时返回 undefined。 */
export function shiftDate(date: string | undefined, days: number, available: string[]): string | undefined {
  if (!date) return undefined;
  const moment = new Date(`${date}T00:00:00Z`);
  moment.setUTCDate(moment.getUTCDate() - days);
  const shifted = moment.toISOString().slice(0, 10);
  return available.includes(shifted) ? shifted : undefined;
}
