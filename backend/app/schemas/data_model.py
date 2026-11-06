from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


ValueType = Literal["float", "int"]
SourceType = Literal[
    "simulated",
    "generated_boundary",
    "manual",
    "weather",
    "remote_sensing",
    "postgis",
    "mock_sensor",
    "mock_weather",
    "mock_survey",
    "mock_lab",
    "mock_record",
    "derived",
    "device_upload",
]
DataMode = Literal["demo", "mock", "device", "manual", "sensor", "remote_sensing", "postgis"]
QualityFlag = Literal["normal", "missing", "outlier", "drift", "error"]
BatchStatus = Literal["pending", "processing", "success", "failed", "partial"]
IssueSeverity = Literal["info", "warning", "error"]
BatchType = Literal["simulated", "manual", "adapter"]
MetricLevel = Literal["plot", "scenario"]
MetricPriority = Literal["core", "auxiliary", "secondary", "derived"]
MetricAggregation = Literal["mean", "sum", "last"]
DeviceType = Literal["field_node", "weather_station"]
DeviceStatus = Literal["online", "offline", "fault"]
StageMethod = Literal["calendar", "gdd", "image", "manual"]
StageStatus = Literal["estimated", "confirmed"]


class NormalRange(BaseModel):
    min: float
    max: float


class Metric(BaseModel):
    metric_code: str
    metric_name: str
    category: str
    unit: str
    value_type: ValueType
    precision: int
    normal_range: NormalRange
    color_scale: str
    description: str
    source_type: SourceType
    level: MetricLevel = "plot"
    priority: MetricPriority = "core"
    frequency: str = "1d"
    aggregation: MetricAggregation = "mean"
    stage_ranges: dict[str, NormalRange] | None = None


class ScenarioDateRange(BaseModel):
    start_date: date | None = None
    end_date: date | None = None


class TwinScenario(BaseModel):
    scenario_id: str
    scenario_name: str
    description: str
    data_mode: DataMode
    plot_count: int
    metric_count: int
    date_range: ScenarioDateRange
    created_at: datetime
    default_date: date | None = None
    crop: str | None = None


class Plot(BaseModel):
    plot_id: str
    plot_code: str
    aliases: list[str] = Field(default_factory=list)
    plot_name: str | None = None
    region: str | None = None
    geometry: dict[str, Any] | None = None
    status: str = "normal"
    area_mu: float | None = None
    variety_name: str | None = None
    transplant_date: date | None = None
    device_ids: list[str] = Field(default_factory=list)
    management_note: str | None = None


class GeoPoint(BaseModel):
    lon: float
    lat: float


class Device(BaseModel):
    device_id: str
    device_code: str
    device_name: str
    device_type: DeviceType
    plot_id: str | None = None
    location: GeoPoint
    metric_codes: list[str]
    status: DeviceStatus = "online"
    last_seen_at: datetime | None = None
    battery_pct: int | None = None
    signal_rssi: int | None = None
    data_source_id: str


class MetricObservation(BaseModel):
    """原始观测长表：传感器为小时读数，调查与化验为单次读数。"""

    id: str
    plot_id: str | None
    plot_code: str | None
    device_id: str | None = None
    metric_code: str
    value: float | int | None
    unit: str
    observed_at: datetime
    batch_id: str
    data_source_id: str
    quality_flag: QualityFlag = "normal"


class DailyMetricValue(BaseModel):
    """按日聚合后的观测，供现有查询接口使用；场景级指标按地块展开。"""

    id: str
    plot_id: str
    plot_code: str
    device_id: str | None = None
    metric_code: str
    value: float | int | None
    value_min: float | int | None = None
    value_max: float | int | None = None
    sample_count: int = 1
    unit: str
    observed_at: date
    batch_id: str
    data_source_id: str
    quality_flag: QualityFlag = "normal"


class ObservationBatch(BaseModel):
    batch_id: str
    scenario_id: str
    data_source_id: str
    batch_name: str
    batch_type: BatchType
    generated_at: datetime
    status: BatchStatus
    record_count: int = 0
    warning_count: int = 0
    error_count: int = 0
    description: str | None = None


class DataSource(BaseModel):
    data_source_id: str
    source_name: str
    source_type: SourceType
    description: str | None = None
    generation_rule: str | None = None
    created_at: datetime


class DataQualityIssue(BaseModel):
    issue_id: str
    scenario_id: str
    batch_id: str | None = None
    data_source_id: str | None = None
    issue_type: QualityFlag
    severity: IssueSeverity
    message: str
    plot_id: str | None = None
    plot_code: str | None = None
    device_id: str | None = None
    metric_code: str | None = None
    observed_at: date | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    value: float | int | None = None


class GrowthStageRecord(BaseModel):
    plot_id: str
    plot_code: str
    stage_code: str
    stage_name: str
    start_date: date
    end_date: date | None = None
    method: StageMethod
    gdd_at_start: float | None = None
    confidence: float
    status: StageStatus = "estimated"


ReminderCategory = Literal["water", "environment", "growth_stage", "device", "data_quality"]
ReminderLevel = Literal["info", "attention", "warning", "critical"]


class ReminderRule(BaseModel):
    rule_code: str
    category: ReminderCategory
    name: str
    applies_to_stages: list[str] = Field(default_factory=list)
    condition: str
    thresholds: dict[str, float]
    default_level: ReminderLevel
    reference: str


class ReminderEvidence(BaseModel):
    observation_ids: list[str] = Field(default_factory=list)
    batch_id: str | None = None
    data_source_id: str | None = None
    issue_id: str | None = None


class Reminder(BaseModel):
    reminder_id: str
    scenario_id: str
    rule_code: str
    category: ReminderCategory
    level: ReminderLevel
    plot_id: str | None = None
    plot_code: str | None = None
    affected_plot_ids: list[str] = Field(default_factory=list)
    device_id: str | None = None
    stage_code: str | None = None
    metric_code: str | None = None
    triggered_at: datetime
    resolved_at: datetime | None = None
    observed_value: float | None = None
    threshold: str
    title: str
    message: str
    suggestion: str
    evidence: ReminderEvidence


class FarmEvent(BaseModel):
    event_id: str
    plot_id: str | None = None
    plot_code: str | None = None
    event_type: str
    event_name: str
    started_at: datetime
    ended_at: datetime | None = None
    description: str
    data_source_id: str
