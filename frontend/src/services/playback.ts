/** 历史回放与生育期时间轴的纯函数。日期一律用 YYYY-MM-DD 字符串，按 UTC 计算避免时区误差。 */

export interface StageLike {
  stage_code: string;
  stage_name: string;
  start_date: string;
  end_date?: string | null;
}

export interface StageSegment {
  stageCode: string;
  stageName: string;
  startDate: string;
  endDate: string;
  left: number;
  width: number;
  color: string;
}

export interface EventLike {
  event_type: string;
  event_name: string;
  started_at: string;
}

export interface DayEvents<T extends EventLike = EventLike> {
  date: string;
  left: number;
  events: T[];
}

/** 生育期色带，见 docs/DESIGN_SYSTEM.md。 */
export const STAGE_COLORS: Record<string, string> = {
  pre_transplant: '#D8DED9',
  recovering: '#B7D7A8',
  tillering: '#7FBF7F',
  jointing_booting: '#3F9B6B',
  heading_flowering: '#D4A72C',
  grain_filling: '#C99A2E',
  maturity: '#B8862B',
};

const DAY_MS = 86_400_000;

function toUtc(iso: string): number {
  const [year, month, day] = iso.slice(0, 10).split('-').map(Number);
  return Date.UTC(year, month - 1, day);
}

function fromUtc(value: number): string {
  return new Date(value).toISOString().slice(0, 10);
}

export function addDays(iso: string, days: number): string {
  return fromUtc(toUtc(iso) + days * DAY_MS);
}

export function daysBetween(start: string, end: string): number {
  return Math.round((toUtc(end) - toUtc(start)) / DAY_MS);
}

export function clampDate(iso: string, start: string, end: string): string {
  if (daysBetween(start, iso) < 0) return start;
  if (daysBetween(iso, end) < 0) return end;
  return iso.slice(0, 10);
}

/** 日期在 [start, end] 上的位置百分比：每天占一格，取格子左边缘。 */
export function datePercent(iso: string, start: string, end: string): number {
  const total = daysBetween(start, end) + 1;
  if (total <= 0) return 0;
  const offset = daysBetween(start, clampDate(iso, start, end));
  return (offset / total) * 100;
}

export function dayWidthPercent(start: string, end: string): number {
  const total = daysBetween(start, end) + 1;
  return total > 0 ? 100 / total : 100;
}

/** 以 iso 为中心取窗口，并夹在季节范围内。 */
export function windowAround(iso: string, before: number, after: number, start: string, end: string) {
  return {
    startDate: clampDate(addDays(iso, -before), start, end),
    endDate: clampDate(addDays(iso, after), start, end),
  };
}

/** 播放到下一天；到季末返回 null。 */
export function nextPlaybackDate(current: string, end: string, step = 1): string | null {
  if (daysBetween(current, end) <= 0) return null;
  return clampDate(addDays(current, step), current, end);
}

export function stageSegments(stages: StageLike[], start: string, end: string): StageSegment[] {
  const sorted = [...stages].sort((a, b) => daysBetween(b.start_date, a.start_date));
  const segments: StageSegment[] = [];
  const first = sorted[0];
  if (first && daysBetween(start, first.start_date) > 0) {
    segments.push(buildSegment('pre_transplant', '插秧前', start, addDays(first.start_date, -1), start, end));
  }
  sorted.forEach((stage, index) => {
    const next = sorted[index + 1];
    const stageEnd = stage.end_date ?? (next ? addDays(next.start_date, -1) : end);
    if (daysBetween(stage.start_date, end) < 0) return;
    segments.push(buildSegment(stage.stage_code, stage.stage_name, stage.start_date, clampDate(stageEnd, start, end), start, end));
  });
  return segments;
}

function buildSegment(code: string, name: string, segmentStart: string, segmentEnd: string, start: string, end: string): StageSegment {
  const left = datePercent(segmentStart, start, end);
  const right = datePercent(segmentEnd, start, end) + dayWidthPercent(start, end);
  return {
    stageCode: code,
    stageName: name,
    startDate: segmentStart,
    endDate: segmentEnd,
    left,
    width: Math.max(right - left, 0),
    color: STAGE_COLORS[code] ?? '#D8DED9',
  };
}

/** 同一天的事件合并为一个标记。 */
export function groupEventsByDay<T extends EventLike>(events: T[], start: string, end: string): Array<DayEvents<T>> {
  const groups = new Map<string, T[]>();
  events.forEach((event) => {
    const day = event.started_at.slice(0, 10);
    if (daysBetween(start, day) < 0 || daysBetween(day, end) < 0) return;
    groups.set(day, [...(groups.get(day) ?? []), event]);
  });
  return [...groups.entries()]
    .sort(([a], [b]) => daysBetween(b, a))
    .map(([date, items]) => ({ date, left: datePercent(date, start, end), events: items }));
}

export function stageOn(stages: StageLike[], iso: string): StageLike | undefined {
  return [...stages]
    .filter((stage) => daysBetween(stage.start_date, iso) >= 0)
    .sort((a, b) => daysBetween(a.start_date, b.start_date))[0];
}
