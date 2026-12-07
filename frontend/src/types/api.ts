export type RegionCode = 'all' | 'east' | 'west';
export type ApiRegionName = '试验一区' | '试验二区';
export type QualityFlag = 'normal' | 'missing' | 'outlier' | 'drift' | 'error' | string;
export type ReminderCategory = 'water' | 'environment' | 'growth_stage' | 'device' | 'data_quality';
export type ReminderLevel = 'info' | 'attention' | 'warning' | 'critical';
export type Granularity = 'day' | 'hour';
export type PlaceholderStatus = 'placeholder' | string;

export interface ApiListResponse<T> {
  items: T[];
  total: number;
}

export interface DateRange {
  start_date?: string | null;
  end_date?: string | null;
}

export interface TwinScenario {
  scenario_id: string;
  scenario_name: string;
  description: string;
  data_mode: string;
  plot_count: number;
  metric_count: number;
  date_range: DateRange;
  created_at: string;
  default_date?: string | null;
  crop?: string | null;
}

export interface TwinStatCard {
  label: string;
  value: string;
  note: string;
}

export interface RegionStatus {
  region: string;
  plot_count: number;
  warning_count: number;
}

export interface ScenarioOverviewResponse {
  scenario: TwinScenario;
  stat_cards: TwinStatCard[];
  health_score: number;
  default_metric_code: string;
  default_observed_at: string;
  quality_counts: Record<string, number>;
  region_status: RegionStatus[];
  data_mode?: string | null;
  season?: { start: string; end: string; crop?: string | null } | null;
  default_date?: string | null;
  as_of_date?: string | null;
  baseline_stage?: StageBrief | null;
  device_summary?: { total: number; online: number; offline: number } | null;
  reminder_summary?: {
    open: number;
    by_level: Partial<Record<ReminderLevel, number>>;
    by_category: Partial<Record<ReminderCategory, number>>;
  } | null;
}

export interface StageBrief {
  stage_code: string;
  stage_name: string;
}

export interface NumberRange {
  min: number;
  max: number;
}

export interface Metric {
  metric_code: string;
  metric_name: string;
  category?: string;
  unit: string;
  value_type?: string;
  precision?: number;
  normal_range?: {
    min?: number | null;
    max?: number | null;
  } | null;
  color_scale?: string | null;
  description?: string;
  source_type?: string;
  level?: 'plot' | 'scenario';
  priority?: 'core' | 'auxiliary' | 'secondary' | 'derived';
  frequency?: string;
  aggregation?: 'mean' | 'sum' | 'last';
  stage_ranges?: Record<string, NumberRange> | null;
}

export interface Plot {
  plot_id: string;
  plot_code: string;
  aliases?: string[];
  plot_name: string;
  region: string;
  geometry?: GeoJsonGeometry;
  status: string;
  area_mu?: number | null;
  variety_name?: string | null;
  transplant_date?: string | null;
  device_ids?: string[];
  management_note?: string | null;
}

export interface GeoJsonGeometry {
  type: string;
  coordinates: unknown;
}

export interface MapFeatureProperties {
  plot_id?: string;
  plot_code?: string;
  plot_name?: string;
  region?: string;
  status?: string;
  metric_code?: string | null;
  value?: number | string | null;
  unit?: string | null;
  observed_at?: string | null;
  quality_flag?: QualityFlag | null;
  fill_color?: string | null;
  batch_id?: string | null;
  data_source_id?: string | null;
  value_min?: number | null;
  value_max?: number | null;
  stage_code?: string | null;
  stage_name?: string | null;
  open_reminder_count?: number;
  max_reminder_level?: ReminderLevel | null;
  /** 仅田面水位图层：当日目标区间（含低温深水护胎等动态调整）。 */
  target_min?: number | null;
  target_max?: number | null;
  target_name?: string | null;
}

export interface MapFeature {
  type: 'Feature';
  geometry: GeoJsonGeometry;
  properties: MapFeatureProperties;
}

export interface MapFeatureCollection {
  type: 'FeatureCollection';
  features: MapFeature[];
}

export interface MapLayer {
  layer_id: string;
  layer_name: string;
  layer_type: 'geojson';
  feature_collection: MapFeatureCollection;
}

export interface MapLegend {
  type?: 'continuous';
  metric_code?: string | null;
  unit?: string | null;
  color_scale?: string | null;
  min?: number | null;
  max?: number | null;
  color_stops?: Array<[number, string]>;
  no_data_color: string;
  missing_color: string;
  outlier_color: string;
  error_color: string;
}

export interface MapLayersResponse {
  layers: MapLayer[];
  metric_code?: string | null;
  observed_at?: string | null;
  legend: MapLegend;
}

export interface PlotMetricSnapshot {
  metric_code: string;
  metric_name: string;
  value: number | string | null;
  unit: string;
  observed_at: string;
  quality_flag: QualityFlag;
  batch_id: string;
  data_source_id: string;
}

export interface PlotSummaryResponse {
  plot: Plot;
  latest_observations: PlotMetricSnapshot[];
  quality_counts: Record<string, number>;
  batch_ids: string[];
  as_of_date?: string | null;
  current_stage?: string | null;
  current_stage_name?: string | null;
  expected_heading_date?: string | null;
  expected_maturity_date?: string | null;
}

export interface PlotSeriesPoint {
  observed_at: string;
  observed_time?: string | null;
  value: number | string | null;
  value_min?: number | null;
  value_max?: number | null;
  quality_flag: QualityFlag;
  batch_id: string;
  data_source_id: string;
}

export interface TargetBandPoint {
  date: string;
  target_code: string;
  target_name: string;
  min: number;
  max: number;
}

export interface MetricSeries {
  metric_code: string;
  metric_name: string;
  unit: string;
  points: PlotSeriesPoint[];
  target_band?: TargetBandPoint[] | null;
}

export interface PlotSeriesResponse {
  plot: Plot;
  series: MetricSeries[];
}

export interface AnalysisFilters {
  metric_code?: string | null;
  observed_at?: string | null;
  region?: string | null;
  start_date?: string | null;
  end_date?: string | null;
}

export interface CorrelationResponse {
  status: PlaceholderStatus;
  message: string;
  matrix: Array<Record<string, unknown>>;
  sample_count: number;
  filters: AnalysisFilters;
}

export interface MetricCompareItem {
  rank: number;
  plot_id: string;
  plot_code: string;
  plot_name?: string | null;
  region?: string | null;
  value: number | string | null;
  unit: string;
  quality_flag: QualityFlag;
  observed_at: string;
}

export interface MetricCompareResponse {
  metric_code: string;
  metric_name: string;
  observed_at: string;
  items: MetricCompareItem[];
  total: number;
  scale_hint?: NumberRange | null;
}


// ---------- v2 新增接口（WP3） ----------

export interface Device {
  device_id: string;
  device_code: string;
  device_name: string;
  device_type: 'field_node' | 'weather_station';
  plot_id?: string | null;
  location: { lon: number; lat: number };
  metric_codes: string[];
  status: 'online' | 'offline' | 'fault';
  last_seen_at?: string | null;
  battery_pct?: number | null;
  signal_rssi?: number | null;
  data_source_id: string;
}

export interface DevicesResponse extends ApiListResponse<Device> {
  as_of: string;
}

export interface DeviceDetailResponse {
  device: Device;
  as_of: string;
  uptime_ratio: number;
  offline_hours: number;
}

export interface WeatherSeriesResponse {
  device_id: string;
  granularity: Granularity;
  series: MetricSeries[];
}

export interface GrowthStageRecord {
  plot_id: string;
  plot_code: string;
  stage_code: string;
  stage_name: string;
  start_date: string;
  end_date?: string | null;
  method: 'calendar' | 'gdd' | 'image' | 'manual';
  gdd_at_start?: number | null;
  confidence: number;
  status: 'estimated' | 'confirmed';
}

export interface GrowthStagesResponse {
  plot_id: string;
  plot_code: string;
  transplant_date?: string | null;
  records: GrowthStageRecord[];
  thresholds: Record<string, number>;
  accumulated_temperature: Array<{ date: string; value: number }>;
  expected_heading_date?: string | null;
  expected_maturity_date?: string | null;
}

export interface FarmEvent {
  event_id: string;
  plot_id?: string | null;
  plot_code?: string | null;
  event_type: string;
  event_name: string;
  started_at: string;
  ended_at?: string | null;
  description: string;
  data_source_id: string;
}

export interface TimelineResponse {
  start_date: string;
  end_date: string;
  default_date?: string | null;
  baseline_plot_id: string;
  baseline_stages: GrowthStageRecord[];
  plot_stages: GrowthStageRecord[];
  events: FarmEvent[];
  reminder_counts: Array<{ date: string; total: number; by_level: Partial<Record<ReminderLevel, number>> }>;
}

export interface ReminderEvidence {
  observation_ids: string[];
  batch_id?: string | null;
  data_source_id?: string | null;
  issue_id?: string | null;
}

export interface Reminder {
  reminder_id: string;
  scenario_id: string;
  rule_code: string;
  category: ReminderCategory;
  level: ReminderLevel;
  plot_id?: string | null;
  plot_code?: string | null;
  affected_plot_ids: string[];
  device_id?: string | null;
  stage_code?: string | null;
  metric_code?: string | null;
  triggered_at: string;
  resolved_at?: string | null;
  observed_value?: number | null;
  threshold: string;
  title: string;
  message: string;
  suggestion: string;
  evidence: ReminderEvidence;
}

export interface RemindersResponse extends ApiListResponse<Reminder> {
  by_category: Partial<Record<ReminderCategory, number>>;
  by_level: Partial<Record<ReminderLevel, number>>;
}

export interface ReminderRule {
  rule_code: string;
  category: ReminderCategory;
  name: string;
  applies_to_stages: string[];
  condition: string;
  thresholds: Record<string, number>;
  default_level: ReminderLevel;
  reference: string;
}

export interface ReminderDetailResponse {
  reminder: Reminder;
  rule: ReminderRule;
  evidence_readings: Array<{
    observation_id: string;
    metric_code: string;
    observed_time: string;
    value: number | null;
    unit: string;
    quality_flag: QualityFlag;
  }>;
}

export interface TrendCompareResponse {
  metric_code: string;
  metric_name: string;
  unit: string;
  granularity: Granularity;
  items: Array<{ plot_id: string; plot_code: string; region?: string | null; series: MetricSeries }>;
}

// ---- 情景推演（WP14） ----

export type IrrigationStrategyCode = 'continuous_flooding' | 'awd';

export interface IrrigationStrategy {
  code: IrrigationStrategyCode;
  name: string;
  rules: string[];
}

export interface IrrigationTotals {
  strategy_code: IrrigationStrategyCode;
  irrigation_mm: number;
  irrigation_m3: number;
  irrigation_count: number;
  rainfall_mm: number;
  drainage_mm: number;
  percolation_mm: number;
  evapotranspiration_mm: number;
  storage_change_mm: number;
  no_standing_water_hours: number;
  root_stress_hours: number;
}

export interface IrrigationSaving {
  irrigation_m3: number;
  irrigation_mm: number;
  irrigation_percent: number | null;
  irrigation_count: number;
}

export interface PlotIrrigationResult {
  plot_id: string;
  plot_code: string;
  region: string | null;
  area_mu: number;
  results: IrrigationTotals[];
  saving: IrrigationSaving;
}

export interface ScenarioPhase {
  strategy_code: IrrigationStrategyCode;
  code: string;
  name: string;
  start_date: string;
  end_date: string;
}

export interface IrrigationScenarioResponse {
  scenario_id: string;
  awd_threshold_cm: number;
  threshold_options: number[];
  root_stress_level_cm: number;
  season_start: string;
  season_end: string;
  strategies: IrrigationStrategy[];
  field: IrrigationTotals[];
  saving: IrrigationSaving;
  plots: PlotIrrigationResult[];
  series: {
    plot_id: string;
    plot_code: string;
    start: string;
    step_hours: number;
    levels: Array<{ strategy_code: IrrigationStrategyCode; values: number[] }>;
  };
  phases: ScenarioPhase[];
  daily: Array<{ date: string; rainfall_mm: number; cumulative_irrigation_m3: Record<string, number> }>;
  assumptions: string[];
}