/** v2 新增接口请求（WP3）。 */

import { http } from './http';

import type {
  DeviceDetailResponse,
  DevicesResponse,
  FarmEvent,
  Granularity,
  GrowthStagesResponse,
  IrrigationScenarioResponse,
  ReminderDetailResponse,
  ReminderRule,
  RemindersResponse,
  TimelineResponse,
  TrendCompareResponse,
  WeatherSeriesResponse,
} from '@/types/api';

type Params = Record<string, string | undefined | null>;

function clean(params: Params): Record<string, string> {
  return Object.fromEntries(Object.entries(params).filter(([, value]) => value !== undefined && value !== null && value !== '')) as Record<string, string>;
}

export async function fetchDevices(date?: string | null) {
  const { data } = await http.get<DevicesResponse>('/devices', { params: clean({ date }) });
  return data;
}

export async function fetchDevice(deviceId: string, date?: string | null) {
  const { data } = await http.get<DeviceDetailResponse>(`/devices/${encodeURIComponent(deviceId)}`, { params: clean({ date }) });
  return data;
}

export async function fetchWeatherSeries(filters: { startDate?: string | null; endDate?: string | null; granularity?: Granularity } = {}) {
  const { data } = await http.get<WeatherSeriesResponse>('/weather/series', {
    params: clean({ start_date: filters.startDate, end_date: filters.endDate, granularity: filters.granularity }),
  });
  return data;
}

export async function fetchGrowthStages(plotId: string) {
  const { data } = await http.get<GrowthStagesResponse>(`/plots/${encodeURIComponent(plotId)}/growth-stages`);
  return data;
}

export async function fetchTimeline(filters: { startDate?: string | null; endDate?: string | null; plotId?: string | null } = {}, scenarioId = 'demo-ricefield-2025') {
  const { data } = await http.get<TimelineResponse>(`/scenarios/${encodeURIComponent(scenarioId)}/timeline`, {
    params: clean({ start_date: filters.startDate, end_date: filters.endDate, plot_id: filters.plotId }),
  });
  return data;
}

export async function fetchFarmEvents(filters: { plotId?: string | null; eventType?: string | null; startDate?: string | null; endDate?: string | null } = {}) {
  const { data } = await http.get<{ items: FarmEvent[]; total: number }>('/farm-events', {
    params: clean({ plot_id: filters.plotId, event_type: filters.eventType, start_date: filters.startDate, end_date: filters.endDate }),
  });
  return data;
}

export async function fetchReminders(filters: {
  date?: string | null;
  category?: string | null;
  level?: string | null;
  plotId?: string | null;
  status?: 'open' | 'resolved' | null;
  startDate?: string | null;
  endDate?: string | null;
} = {}) {
  const { data } = await http.get<RemindersResponse>('/reminders', {
    params: clean({
      date: filters.date,
      category: filters.category,
      level: filters.level,
      plot_id: filters.plotId,
      status: filters.status,
      start_date: filters.startDate,
      end_date: filters.endDate,
    }),
  });
  return data;
}

export async function fetchReminderDetail(reminderId: string) {
  const { data } = await http.get<ReminderDetailResponse>(`/reminders/${encodeURIComponent(reminderId)}`);
  return data;
}

export async function fetchReminderRules() {
  const { data } = await http.get<{ items: ReminderRule[]; total: number }>('/reminders/rules');
  return data;
}

export async function fetchTrendCompare(filters: {
  metricCode: string;
  startDate?: string | null;
  endDate?: string | null;
  plotIds?: string[];
  granularity?: Granularity;
}) {
  const { data } = await http.get<TrendCompareResponse>('/analysis/trend-compare', {
    params: clean({
      metric_code: filters.metricCode,
      start_date: filters.startDate,
      end_date: filters.endDate,
      plot_ids: filters.plotIds?.join(','),
      granularity: filters.granularity,
    }),
  });
  return data;
}

/** 情景推演：常规淹灌与干湿交替的模拟对比（WP14）。 */
export async function fetchIrrigationScenarios(filters: { plotId?: string | null; awdThresholdCm?: number } = {}) {
  const { data } = await http.get<IrrigationScenarioResponse>('/analysis/irrigation-scenarios', {
    params: clean({ plot_id: filters.plotId, awd_threshold_cm: filters.awdThresholdCm?.toString() }),
  });
  return data;
}
