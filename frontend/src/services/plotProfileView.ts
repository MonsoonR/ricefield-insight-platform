/** 地块画像页的纯函数：设备名、指标变化、指标分组、当日提醒。不引用其它 service。 */

export type SnapshotGroup = 'monitor' | 'survey' | 'lab';

/** "demo-ricefield-2025-FN-A02" → "FN-A02"；识别不了时原样返回。 */
export function deviceLabel(deviceId: string | null | undefined): string {
  if (!deviceId) return '--';
  const match = /((?:FN|WS)-[A-Z0-9]+)$/.exec(deviceId);
  return match ? match[1] : deviceId;
}

/** 按采样频率分组：小时级为田间监测，日 / 5 日为长势与调查，按季为化验。 */
export function snapshotGroup(frequency: string | null | undefined): SnapshotGroup {
  if (frequency === 'season') return 'lab';
  if (frequency === '1h') return 'monitor';
  return 'survey';
}

export interface SnapshotChange {
  text: string;
  direction: 'up' | 'down' | 'flat' | 'none';
}

/**
 * 与上一次观测的差值（带单位），不用百分比：水位、温度在 0 附近时百分比没有意义。
 * 只表示方向，不表示好坏，界面用中性色。
 */
export function snapshotChange(current: number | null, previous: number | null, unit = '', digits = 1): SnapshotChange {
  if (current === null || previous === null || !Number.isFinite(current) || !Number.isFinite(previous)) {
    return { text: '--', direction: 'none' };
  }
  const diff = Number((current - previous).toFixed(digits));
  if (diff === 0) return { text: '持平', direction: 'flat' };
  const suffix = unit ? ` ${unit}` : '';
  return { text: `${diff > 0 ? '+' : ''}${diff}${suffix}`, direction: diff > 0 ? 'up' : 'down' };
}

interface ReminderLike {
  level: string;
  triggered_at: string;
  resolved_at?: string | null;
}

const LEVEL_RANK: Record<string, number> = { info: 0, attention: 1, warning: 2, critical: 3 };

/** 在某一天仍处于触发状态的提醒（触发日 ≤ date，且未解除或解除日 ≥ date）。 */
export function remindersActiveOn<T extends ReminderLike>(items: T[], date: string | null | undefined): T[] {
  if (!date) return items.filter((item) => !item.resolved_at);
  return items.filter((item) =>
    item.triggered_at.slice(0, 10) <= date && (!item.resolved_at || item.resolved_at.slice(0, 10) >= date),
  );
}

export function worstReminderLevel(items: ReminderLike[]): string | null {
  return items.reduce<string | null>(
    (worst, item) => (worst === null || (LEVEL_RANK[item.level] ?? 0) > (LEVEL_RANK[worst] ?? 0) ? item.level : worst),
    null,
  );
}
