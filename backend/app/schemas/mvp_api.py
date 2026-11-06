from __future__ import annotations

import datetime as dt
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel

from app.schemas.data_model import (
    Metric,
    Plot,
    QualityFlag,
    ScenarioDateRange,
    TwinScenario,
)


class ScenariosResponse(BaseModel):
    items: list[TwinScenario]
    total: int
    current_scenario_id: str


class ScenarioQuery(BaseModel):
    scenario_id: str | None = None


class MetricsResponse(BaseModel):
    items: list[Metric]
    total: int


class PlotListQuery(BaseModel):
    scenario_id: str | None = None
    region: str | None = None
    status: str | None = None


class PlotsResponse(BaseModel):
    items: list[Plot]
    total: int


class DatesQuery(BaseModel):
    scenario_id: str | None = None
    metric_code: str | None = None
    plot_id: str | None = None


class DatesResponse(BaseModel):
    items: list[date]
    total: int


class TwinStatCard(BaseModel):
    label: str
    value: str
    note: str


class RegionStatus(BaseModel):
    region: str
    plot_count: int
    warning_count: int


class SeasonInfo(BaseModel):
    start: date
    end: date
    crop: str | None = None


class StageBrief(BaseModel):
    stage_code: str
    stage_name: str


class DeviceSummary(BaseModel):
    total: int
    online: int
    offline: int


class ReminderSummary(BaseModel):
    open: int
    by_level: dict[str, int]
    by_category: dict[str, int]


class OverviewQuery(BaseModel):
    date: dt.date | None = None


class ScenarioOverviewResponse(BaseModel):
    scenario: TwinScenario
    stat_cards: list[TwinStatCard]
    health_score: int
    default_metric_code: str
    default_observed_at: date
    quality_counts: dict[str, int]
    region_status: list[RegionStatus]
    data_mode: str | None = None
    season: SeasonInfo | None = None
    default_date: date | None = None
    as_of_date: date | None = None
    baseline_stage: StageBrief | None = None
    device_summary: DeviceSummary | None = None
    reminder_summary: ReminderSummary | None = None


class MapLayersQuery(BaseModel):
    scenario_id: str | None = None
    metric_code: str | None = None
    observed_at: date | None = None
    region: str | None = None


class MapLegend(BaseModel):
    type: Literal["continuous"] = "continuous"
    metric_code: str | None = None
    unit: str | None = None
    color_scale: str | None = None
    min: float | None = None
    max: float | None = None
    color_stops: list[tuple[float, str]] = []
    no_data_color: str = "#D9D9D9"
    missing_color: str = "#BFBFBF"
    outlier_color: str = "#FA8C16"
    error_color: str = "#D4380D"


class GeoJsonLayer(BaseModel):
    layer_id: str
    layer_name: str
    layer_type: Literal["geojson"]
    feature_collection: dict[str, Any]


class MapLayersResponse(BaseModel):
    layers: list[GeoJsonLayer]
    metric_code: str | None = None
    observed_at: date | None = None
    legend: MapLegend


class PlotMetricSnapshot(BaseModel):
    metric_code: str
    metric_name: str
    value: float | int | None
    unit: str
    observed_at: date
    quality_flag: QualityFlag
    batch_id: str
    data_source_id: str


class PlotSummaryQuery(BaseModel):
    scenario_id: str | None = None
    date: dt.date | None = None


class PlotSummaryResponse(BaseModel):
    plot: Plot
    latest_observations: list[PlotMetricSnapshot]
    quality_counts: dict[str, int]
    batch_ids: list[str]
    as_of_date: date | None = None
    current_stage: str | None = None
    current_stage_name: str | None = None
    expected_heading_date: date | None = None
    expected_maturity_date: date | None = None


class PlotSeriesQuery(BaseModel):
    scenario_id: str | None = None
    metric_code: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    granularity: Literal["day", "hour"] = "day"


class SeriesPoint(BaseModel):
    observed_at: date
    observed_time: datetime | None = None
    value: float | int | None
    value_min: float | int | None = None
    value_max: float | int | None = None
    quality_flag: QualityFlag
    batch_id: str
    data_source_id: str


class TargetBandPoint(BaseModel):
    date: dt.date
    target_code: str
    target_name: str
    min: float
    max: float


class MetricSeries(BaseModel):
    metric_code: str
    metric_name: str
    unit: str
    points: list[SeriesPoint]
    target_band: list[TargetBandPoint] | None = None


class PlotSeriesResponse(BaseModel):
    plot: Plot
    series: list[MetricSeries]


class AnalysisQuery(BaseModel):
    scenario_id: str | None = None
    metric_code: str | None = None
    observed_at: date | None = None
    region: str | None = None
    start_date: date | None = None
    end_date: date | None = None


class CorrelationResponse(BaseModel):
    status: Literal["placeholder"]
    message: str
    matrix: list[dict[str, Any]]
    sample_count: int
    filters: AnalysisQuery


class MetricCompareItem(BaseModel):
    rank: int
    plot_id: str
    plot_code: str
    plot_name: str | None = None
    region: str | None = None
    value: float | int | None
    unit: str
    quality_flag: QualityFlag
    observed_at: date


class ScaleHint(BaseModel):
    min: float
    max: float


class MetricCompareResponse(BaseModel):
    metric_code: str
    metric_name: str
    observed_at: date
    items: list[MetricCompareItem]
    total: int
    scale_hint: ScaleHint | None = None


class WarningItem(BaseModel):
    warning_id: str
    scenario_id: str
    warning_type: QualityFlag
    severity: Literal["info", "warning", "error"]
    plot_id: str
    plot_code: str
    plot_name: str | None = None
    region: str | None = None
    metric_code: str
    metric_name: str
    observed_at: date
    value: float | int | None = None
    message: str


class WarningsResponse(BaseModel):
    items: list[WarningItem]
    total: int
    filters: AnalysisQuery
