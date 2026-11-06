import type { QualityStatus } from '@/types/common';

export type StatusLevel = 'normal' | 'watch' | 'warning' | 'critical' | 'empty';

export interface StatusMeta {
  level: StatusLevel;
  label: string;
  color: string;
  background: string;
  border: string;
}

export const statusLevelMeta: Record<StatusLevel, StatusMeta> = {
  normal: {
    level: 'normal',
    label: '正常',
    color: 'var(--rf-status-normal)',
    background: 'var(--rf-status-normal-bg)',
    border: 'var(--rf-status-normal-line)',
  },
  watch: {
    level: 'watch',
    label: '关注',
    color: 'var(--rf-status-watch)',
    background: 'var(--rf-status-watch-bg)',
    border: 'var(--rf-status-watch-line)',
  },
  warning: {
    level: 'warning',
    label: '预警',
    color: 'var(--rf-status-warning)',
    background: 'var(--rf-status-warning-bg)',
    border: 'var(--rf-status-warning-line)',
  },
  critical: {
    level: 'critical',
    label: '严重',
    color: 'var(--rf-status-critical)',
    background: 'var(--rf-status-critical-bg)',
    border: 'var(--rf-status-critical-line)',
  },
  empty: {
    level: 'empty',
    label: '无数据',
    color: 'var(--rf-status-empty)',
    background: 'var(--rf-status-empty-bg)',
    border: 'var(--rf-status-empty-line)',
  },
};

export function mapQualityToStatus(value?: string | null): StatusLevel {
  switch (value) {
    case 'normal':
    case 'success':
      return 'normal';
    case 'watch':
    case 'missing':
      return 'watch';
    case 'warning':
    case 'outlier':
    case 'drift':
    case 'abnormal':
      return 'warning';
    case 'error':
    case 'critical':
      return 'critical';
    case 'empty':
    case 'no_data':
    case '':
    case null:
    case undefined:
      return 'empty';
    default:
      return 'empty';
  }
}

export function statusMetaFromQuality(value?: string | null): StatusMeta {
  return statusLevelMeta[mapQualityToStatus(value)];
}

export type ReminderLevelCode = 'info' | 'attention' | 'warning' | 'critical';
export type ReminderCategoryCode = 'water' | 'environment' | 'growth_stage' | 'device' | 'data_quality';

/** 智能提醒级别：提示用水体蓝，其余沿用状态色。 */
export const reminderLevelMeta: Record<ReminderLevelCode, StatusMeta> = {
  info: {
    level: 'normal',
    label: '提示',
    color: 'var(--rf-status-info)',
    background: 'var(--rf-status-info-bg)',
    border: 'var(--rf-status-info-line)',
  },
  attention: { ...statusLevelMeta.watch },
  warning: { ...statusLevelMeta.warning },
  critical: { ...statusLevelMeta.critical },
};

export const reminderLevelOrder: Record<ReminderLevelCode, number> = { info: 0, attention: 1, warning: 2, critical: 3 };

export const reminderCategoryLabel: Record<ReminderCategoryCode, string> = {
  water: '水分',
  environment: '环境',
  growth_stage: '生育期',
  device: '设备',
  data_quality: '数据质量',
};

export function reminderMeta(level?: string | null): StatusMeta {
  return reminderLevelMeta[(level ?? 'info') as ReminderLevelCode] ?? reminderLevelMeta.info;
}

export const qualityStatusMeta: Record<QualityStatus, { color: string; label: string }> = {
  normal: { color: 'success', label: '正常' },
  abnormal: { color: 'error', label: '预警' },
  missing: { color: 'warning', label: '关注' },
  empty: { color: 'default', label: '无数据' },
};
