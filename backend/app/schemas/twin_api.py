"""v2 新增接口的请求与响应结构：设备、气象、生育期、时间轴、农事事件、智能提醒、趋势对比。"""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.data_model import Device, FarmEvent, GrowthStageRecord, Reminder, ReminderRule
from app.schemas.mvp_api import MetricSeries

Granularity = Literal["day", "hour"]


class DateQuery(BaseModel):
    scenario_id: str | None = None
    date: dt.date | None = None


class DevicesResponse(BaseModel):
    items: list[Device]
    total: int
    as_of: dt.datetime


class DeviceDetailResponse(BaseModel):
    device: Device
    as_of: dt.datetime
    uptime_ratio: float = Field(description="季初至该时刻有读数的小时占比")
    offline_hours: int


class RangeQuery(BaseModel):
    scenario_id: str | None = None
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    granularity: Granularity = "day"


class WeatherSeriesResponse(BaseModel):
    device_id: str
    granularity: Granularity
    series: list[MetricSeries]


class GddPoint(BaseModel):
    date: dt.date
    value: float


class GrowthStagesResponse(BaseModel):
    plot_id: str
    plot_code: str
    transplant_date: dt.date | None
    records: list[GrowthStageRecord]
    thresholds: dict[str, float]
    accumulated_temperature: list[GddPoint]
    expected_heading_date: dt.date | None = None
    expected_maturity_date: dt.date | None = None


class TimelineQuery(BaseModel):
    scenario_id: str | None = None
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    plot_id: str | None = None


class ReminderDayCount(BaseModel):
    date: dt.date
    total: int
    by_level: dict[str, int]


class TimelineResponse(BaseModel):
    start_date: dt.date
    end_date: dt.date
    default_date: dt.date | None
    baseline_plot_id: str
    baseline_stages: list[GrowthStageRecord]
    plot_stages: list[GrowthStageRecord] = []
    events: list[FarmEvent]
    reminder_counts: list[ReminderDayCount]


class FarmEventsQuery(BaseModel):
    scenario_id: str | None = None
    plot_id: str | None = None
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    event_type: str | None = None


class FarmEventsResponse(BaseModel):
    items: list[FarmEvent]
    total: int


class RemindersQuery(BaseModel):
    scenario_id: str | None = None
    category: str | None = None
    level: str | None = None
    plot_id: str | None = None
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    status: Literal["open", "resolved"] | None = None
    date: dt.date | None = Field(default=None, description="只返回该日活跃（任一时刻未解除）的提醒")


class RemindersResponse(BaseModel):
    items: list[Reminder]
    total: int
    by_category: dict[str, int]
    by_level: dict[str, int]


class EvidenceReading(BaseModel):
    observation_id: str
    metric_code: str
    observed_time: dt.datetime
    value: float | int | None
    unit: str
    quality_flag: str


class ReminderDetailResponse(BaseModel):
    reminder: Reminder
    rule: ReminderRule
    evidence_readings: list[EvidenceReading]


class ReminderRulesResponse(BaseModel):
    items: list[ReminderRule]
    total: int


class TrendCompareQuery(BaseModel):
    scenario_id: str | None = None
    metric_code: str | None = None
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    plot_ids: str | None = Field(default=None, description="逗号分隔的地块 ID，留空为全部")
    granularity: Granularity = "day"


class PlotTrend(BaseModel):
    plot_id: str
    plot_code: str
    region: str | None
    series: MetricSeries


class TrendCompareResponse(BaseModel):
    metric_code: str
    metric_name: str
    unit: str
    granularity: Granularity
    items: list[PlotTrend]


# ---- 情景推演（WP14）：同一气象下常规淹灌与干湿交替的模拟对比 ----

IrrigationStrategyCode = Literal["continuous_flooding", "awd"]


class IrrigationScenarioQuery(BaseModel):
    scenario_id: str | None = None
    plot_id: str | None = Field(default=None, description="水位过程展示的地块，默认对照田 A01")
    awd_threshold_cm: int = Field(default=15, description="干湿交替落干深度：水位降到田面下多少厘米再复水，可选 10 / 15 / 20")


class IrrigationStrategy(BaseModel):
    code: IrrigationStrategyCode
    name: str
    rules: list[str]


class IrrigationTotals(BaseModel):
    """一种策略的全季合计。mm 为水深；全场合计时按地块面积加权。"""

    strategy_code: IrrigationStrategyCode
    irrigation_mm: float
    irrigation_m3: float
    irrigation_count: int
    rainfall_mm: float
    drainage_mm: float
    percolation_mm: float
    evapotranspiration_mm: float
    storage_change_mm: float
    no_standing_water_hours: int
    root_stress_hours: int


class IrrigationSaving(BaseModel):
    """干湿交替相对常规淹灌的节省量（正数为节省）。"""

    irrigation_m3: float
    irrigation_mm: float
    irrigation_percent: float | None
    irrigation_count: int


class PlotIrrigationResult(BaseModel):
    plot_id: str
    plot_code: str
    region: str | None
    area_mu: float
    results: list[IrrigationTotals]
    saving: IrrigationSaving


class ScenarioPhase(BaseModel):
    strategy_code: IrrigationStrategyCode
    code: str
    name: str
    start_date: dt.date
    end_date: dt.date


class StrategyLevels(BaseModel):
    strategy_code: IrrigationStrategyCode
    values: list[float]


class IrrigationLevelSeries(BaseModel):
    """选中地块的逐时田面水位：第 i 个值对应 start + i × step_hours。"""

    plot_id: str
    plot_code: str
    start: dt.datetime
    step_hours: int
    levels: list[StrategyLevels]


class ScenarioDaily(BaseModel):
    date: dt.date
    rainfall_mm: float
    cumulative_irrigation_m3: dict[str, float] = Field(description="策略编码 → 全场累计灌水量")


class IrrigationScenarioResponse(BaseModel):
    scenario_id: str
    awd_threshold_cm: int
    threshold_options: list[int]
    root_stress_level_cm: float
    season_start: dt.date
    season_end: dt.date
    strategies: list[IrrigationStrategy]
    field: list[IrrigationTotals]
    saving: IrrigationSaving
    plots: list[PlotIrrigationResult]
    series: IrrigationLevelSeries
    phases: list[ScenarioPhase]
    daily: list[ScenarioDaily]
    assumptions: list[str]
