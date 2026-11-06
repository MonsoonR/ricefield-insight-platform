/** 色阶图例的纯函数：渐变字符串、刻度、按数值取色（与后端 services/color_scale.py 口径一致）。 */

export type ColorStop = [number, string];

export interface LegendTick {
  value: number;
  label: string;
  percent: number;
}

export const NO_DATA_COLOR = '#CFD6D1';

export function buildLegendGradient(stops: ColorStop[]): string {
  if (!stops.length) return NO_DATA_COLOR;
  if (stops.length === 1) return stops[0][1];
  const first = stops[0][0];
  const span = stops[stops.length - 1][0] - first || 1;
  const parts = stops.map(([value, color]) => `${color} ${(((value - first) / span) * 100).toFixed(1)}%`);
  return `linear-gradient(90deg, ${parts.join(', ')})`;
}

export function buildLegendTicks(stops: ColorStop[], precision = 1): LegendTick[] {
  if (!stops.length) return [];
  const first = stops[0][0];
  const span = stops[stops.length - 1][0] - first || 1;
  return stops.map(([value]) => ({
    value,
    label: formatTick(value, precision),
    percent: ((value - first) / span) * 100,
  }));
}

export function colorForValue(value: number | null | undefined, stops: ColorStop[]): string {
  if (value === null || value === undefined || Number.isNaN(value) || !stops.length) return NO_DATA_COLOR;
  if (value <= stops[0][0]) return stops[0][1];
  const last = stops[stops.length - 1];
  if (value >= last[0]) return last[1];
  for (let index = 0; index < stops.length - 1; index += 1) {
    const [v0, c0] = stops[index];
    const [v1, c1] = stops[index + 1];
    if (value >= v0 && value <= v1) {
      return mixHex(c0, c1, v1 > v0 ? (value - v0) / (v1 - v0) : 0);
    }
  }
  return last[1];
}

function mixHex(start: string, end: string, ratio: number): string {
  const a = hexToRgb(start);
  const b = hexToRgb(end);
  const mixed = a.map((channel, index) => Math.round(channel + (b[index] - channel) * ratio));
  return `#${mixed.map((channel) => channel.toString(16).padStart(2, '0')).join('').toUpperCase()}`;
}

function hexToRgb(hex: string): [number, number, number] {
  const clean = hex.replace('#', '');
  return [0, 2, 4].map((offset) => Number.parseInt(clean.slice(offset, offset + 2), 16)) as [number, number, number];
}

function formatTick(value: number, precision: number): string {
  const rounded = Number(value.toFixed(precision));
  return Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(precision);
}
