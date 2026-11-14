from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from app.core.metric_dictionary import DEFAULT_METRIC_CODE, METRIC_DICTIONARY, get_metric_by_code
from app.schemas.data_model import (
    DailyMetricValue,
    DataQualityIssue,
    DataSource,
    Device,
    FarmEvent,
    GrowthStageRecord,
    Metric,
    ObservationBatch,
    Plot,
)
from app.schemas.mvp_api import (
    AnalysisQuery,
    CorrelationResponse,
    GeoJsonLayer,
    MapLayersQuery,
    MapLayersResponse,
    MapLegend,
    MetricCompareItem,
    MetricCompareResponse,
    MetricSeries,
    MetricsResponse,
    PlotListQuery,
    PlotMetricSnapshot,
    PlotSeriesQuery,
    PlotSeriesResponse,
    PlotSummaryResponse,
    PlotsResponse,
    RegionStatus,
    DeviceSummary,
    ReminderSummary,
    ScaleHint,
    ScenarioOverviewResponse,
    ScenariosResponse,
    SeasonInfo,
    SeriesPoint,
    StageBrief,
    TwinStatCard,
    WarningItem,
    WarningsResponse,
)
from app.services import twin_queries
from app.services.color_scale import color_for
from app.services.mock import build_mock_bundle
from app.services.mock import config as mock_config


QUALITY_FLAG_ORDER = ("error", "missing", "normal", "outlier", "drift")
NO_DATA_COLOR = "#D9D9D9"
MISSING_COLOR = "#BFBFBF"
OUTLIER_COLOR = "#FA8C16"
ERROR_COLOR = "#D4380D"
NORMAL_COLOR = "#52C41A"
DEFAULT_SCENARIO_ID = mock_config.SCENARIO_ID
DEFAULT_SCENARIO_NAME = mock_config.SCENARIO_NAME
DEFAULT_SCENARIO_CREATED_AT = mock_config.GENERATED_AT


@dataclass(frozen=True)
class MvpDataSnapshot:
    """observations 为按日聚合值；原始小时读数保存在 Mock bundle 中。"""

    metrics: list[Metric]
    plots: list[Plot]
    observations: list[DailyMetricValue]
    observation_batches: list[ObservationBatch]
    data_sources: list[DataSource]
    quality_issues: list[DataQualityIssue]
    devices: list[Device]
    growth_stages: list[GrowthStageRecord]
    farm_events: list[FarmEvent]


class MvpDataStore:
    def __init__(
        self,
        *,
        geojson_dir: str | Path | None = None,
        observations_dir: str | Path | None = None,
    ) -> None:
        self.geojson_dir = Path(geojson_dir) if geojson_dir is not None else None
        self.observations_dir = Path(observations_dir) if observations_dir is not None else None
        self._snapshot: MvpDataSnapshot | None = None

    def get_snapshot(self) -> MvpDataSnapshot:
        if self._snapshot is None:
            self._snapshot = self._load_snapshot()
        return self._snapshot

    def list_scenarios(self) -> ScenariosResponse:
        scenario = self.get_current_scenario()
        return ScenariosResponse(
            items=[scenario],
            total=1,
            current_scenario_id=DEFAULT_SCENARIO_ID,
        )

    def get_current_scenario(self):
        return self.get_scenario(DEFAULT_SCENARIO_ID)

    def get_scenario(self, scenario_id: str):
        if scenario_id != DEFAULT_SCENARIO_ID:
            return None
        return build_mock_bundle().scenario

    def get_scenario_overview(
        self,
        scenario_id: str | None = None,
        as_of: date | None = None,
    ) -> ScenarioOverviewResponse:
        scenario = self.get_scenario(scenario_id or DEFAULT_SCENARIO_ID)
        if scenario is None:
            raise ValueError(scenario_id or "")

        snapshot = self.get_snapshot()
        dates = self.list_dates(metric_code=DEFAULT_METRIC_CODE)
        quality_counts = _quality_counts(snapshot.observations)
        issue_total = len(snapshot.quality_issues)
        total_records = sum(quality_counts.values()) or 1
        start_date = dates[0]
        end_date = dates[-1]
        default_date = scenario.default_date if scenario.default_date in dates else end_date
        day = as_of or default_date
        devices = twin_queries.device_states(day)
        online = sum(1 for device in devices if device.status == "online")
        active = twin_queries.active_reminders(day)
        by_category, by_level = twin_queries.count_reminders(active)
        stage_code, stage_name = twin_queries.stage_on(twin_queries.plot_code_of(snapshot.plots[0].plot_id), day)
        return ScenarioOverviewResponse(
            data_mode=scenario.data_mode,
            season=SeasonInfo(start=start_date, end=end_date, crop=scenario.crop),
            default_date=default_date,
            as_of_date=day,
            baseline_stage=StageBrief(stage_code=stage_code, stage_name=stage_name),
            device_summary=DeviceSummary(total=len(devices), online=online, offline=len(devices) - online),
            reminder_summary=ReminderSummary(open=len(active), by_level=by_level, by_category=by_category),
            scenario=scenario,
            stat_cards=[
                TwinStatCard(label="地块数量", value=str(len(snapshot.plots)), note="程序生成示例地块（Mock）"),
                TwinStatCard(label="指标数量", value=str(len(snapshot.metrics)), note="数字孪生指标字典"),
                TwinStatCard(
                    label="观测天数",
                    value=str(len(dates)),
                    note=f"{start_date.isoformat()} 至 {end_date.isoformat()}",
                ),
                # 标签沿用"预警数量"保持前端兼容；当前统计的是数据质量问题，智能提醒在 WP2/WP3 接入。
                TwinStatCard(label="预警数量", value=str(issue_total), note="数据质量问题：缺失、突变与漂移"),
            ],
            health_score=round(100 * quality_counts["normal"] / total_records),
            default_metric_code=DEFAULT_METRIC_CODE,
            default_observed_at=default_date,
            quality_counts=quality_counts,
            region_status=self._region_status(snapshot),
        )

    def list_metrics(self) -> MetricsResponse:
        metrics = self.get_snapshot().metrics
        return MetricsResponse(items=metrics, total=len(metrics))

    def list_plots(self, query: PlotListQuery) -> PlotsResponse:
        plots = self.get_snapshot().plots
        if query.region:
            plots = [plot for plot in plots if plot.region == query.region]
        if query.status:
            plots = [plot for plot in plots if plot.status == query.status]
        return PlotsResponse(items=plots, total=len(plots))

    def list_dates(self, metric_code: str | None = None, plot_id: str | None = None) -> list[date]:
        observations = self._filter_observations(metric_code=metric_code, plot_id=plot_id)
        return sorted({record.observed_at for record in observations})

    def get_plot(self, plot_id: str) -> Plot | None:
        return next((plot for plot in self.get_snapshot().plots if plot.plot_id == plot_id), None)

    def get_map_layers(self, query: MapLayersQuery) -> MapLayersResponse:
        snapshot = self.get_snapshot()
        plots = snapshot.plots
        if query.region:
            plots = [plot for plot in plots if plot.region == query.region]

        observations_by_plot = self._latest_observations_by_plot(
            metric_code=query.metric_code,
            observed_at=query.observed_at,
        )
        metric = get_metric_by_code(query.metric_code) if query.metric_code else None
        stops = list(twin_queries.legend_stops(metric.metric_code)) if metric else []
        stats_day = query.observed_at or self.get_current_scenario().default_date
        reminder_stats = twin_queries.plot_reminder_stats(stats_day) if stats_day else {}
        features = []
        for plot in plots:
            feature = self._plot_feature(plot, observations_by_plot.get(plot.plot_id), metric)
            properties = feature["properties"]
            observation = observations_by_plot.get(plot.plot_id)
            if stops:
                properties["fill_color"] = color_for(observation.value if observation else None, stops)
            properties["value_min"] = observation.value_min if observation else None
            properties["value_max"] = observation.value_max if observation else None
            if stats_day:
                stage_code, stage_name = twin_queries.stage_on(plot.plot_code, stats_day)
                count, level = reminder_stats.get(plot.plot_id, (0, None))
                properties.update(
                    stage_code=stage_code,
                    stage_name=stage_name,
                    open_reminder_count=count,
                    max_reminder_level=level,
                )
                # 田面水位附带当日目标区间（含低温深水护胎等动态调整），供地块列表判断偏低 / 偏高。
                if metric and metric.metric_code == "water_level":
                    band = twin_queries.target_band_points(plot.plot_code, [stats_day])[0]
                    properties.update(target_min=band.min, target_max=band.max, target_name=band.target_name)
            features.append(feature)
        layer = GeoJsonLayer(
            layer_id="plots",
            layer_name="地块边界",
            layer_type="geojson",
            feature_collection={"type": "FeatureCollection", "features": features},
        )
        return MapLayersResponse(
            layers=[layer],
            metric_code=query.metric_code,
            observed_at=query.observed_at,
            legend=MapLegend(
                metric_code=metric.metric_code if metric else None,
                unit=metric.unit if metric else None,
                color_scale=metric.color_scale if metric else None,
                min=stops[0][0] if stops else None,
                max=stops[-1][0] if stops else None,
                color_stops=stops,
                no_data_color=twin_queries.NO_DATA_COLOR,
            ),
        )

    def get_plot_summary(self, plot_id: str, as_of: date | None = None) -> PlotSummaryResponse | None:
        """as_of 给定时，最新观测与生育期按截至该日的口径返回（用于回放）。"""
        plot = self.get_plot(plot_id)
        if plot is None:
            return None

        observations = self._filter_observations(plot_id=plot_id, end_date=as_of)
        latest = self._latest_observations_by_metric(observations)
        quality_counts = _quality_counts(observations)
        day = as_of or self.get_current_scenario().date_range.end_date
        stage_code, stage_name = twin_queries.stage_on(plot.plot_code, day)
        heading, maturity = twin_queries.expected_dates(plot.plot_code)
        return PlotSummaryResponse(
            plot=plot,
            latest_observations=[self._snapshot_from_observation(record) for record in latest],
            quality_counts={flag: count for flag, count in quality_counts.items() if count},
            batch_ids=sorted({record.batch_id for record in observations}),
            as_of_date=day,
            current_stage=stage_code,
            current_stage_name=stage_name,
            expected_heading_date=heading,
            expected_maturity_date=maturity,
        )

    def get_plot_series(
        self,
        plot_id: str,
        query: PlotSeriesQuery,
    ) -> PlotSeriesResponse | None:
        plot = self.get_plot(plot_id)
        if plot is None:
            return None

        observations = self._filter_observations(
            plot_id=plot_id,
            metric_code=query.metric_code,
            start_date=query.start_date,
            end_date=query.end_date,
        )
        grouped: dict[str, list[DailyMetricValue]] = {}
        for record in observations:
            grouped.setdefault(record.metric_code, []).append(record)

        series = []
        for metric_code in sorted(grouped):
            metric = get_metric_by_code(metric_code)
            if metric is None:
                continue
            records = sorted(grouped[metric_code], key=_observation_sort_key)
            if query.granularity == "hour" and metric.frequency == "1h":
                owner = plot.plot_code if metric.level == "plot" else mock_config.WEATHER_STATION_ID
                points = twin_queries.hourly_points(owner, metric_code, query.start_date, query.end_date)
            else:
                points = [self._series_point(record) for record in records]
            target_band = None
            if metric_code == "water_level":
                target_band = twin_queries.target_band_points(
                    plot.plot_code, [record.observed_at for record in records]
                )
            series.append(
                MetricSeries(
                    metric_code=metric.metric_code,
                    metric_name=metric.metric_name,
                    unit=metric.unit,
                    points=points,
                    target_band=target_band,
                )
            )
        return PlotSeriesResponse(plot=plot, series=series)

    def get_correlation_placeholder(self, query: AnalysisQuery) -> CorrelationResponse:
        return CorrelationResponse(
            status="placeholder",
            message="第一阶段暂不计算相关性，当前返回稳定占位结构。",
            matrix=[],
            sample_count=0,
            filters=query,
        )

    def get_metric_compare(self, query: AnalysisQuery) -> MetricCompareResponse:
        metric_code = query.metric_code or DEFAULT_METRIC_CODE
        metric = get_metric_by_code(metric_code)
        if metric is None:
            raise ValueError(metric_code)
        dates = self.list_dates(metric_code=metric_code)
        default_date = self.get_current_scenario().default_date
        observed_at = query.observed_at or (default_date if default_date in dates else dates[-1])
        observations_by_plot = self._latest_observations_by_plot(
            metric_code=metric_code,
            observed_at=observed_at,
        )
        plots = self.get_snapshot().plots
        if query.region:
            plots = [plot for plot in plots if plot.region == query.region]

        rows: list[tuple[Plot, DailyMetricValue]] = [
            (plot, observations_by_plot[plot.plot_id])
            for plot in plots
            if plot.plot_id in observations_by_plot
        ]
        rows.sort(key=lambda row: (row[1].value is None, -(row[1].value or 0), row[0].plot_code))
        items = [
            MetricCompareItem(
                rank=index + 1,
                plot_id=plot.plot_id,
                plot_code=plot.plot_code,
                plot_name=plot.plot_name,
                region=plot.region,
                value=record.value,
                unit=record.unit,
                quality_flag=record.quality_flag,
                observed_at=record.observed_at,
            )
            for index, (plot, record) in enumerate(rows)
        ]
        values = [float(item.value) for item in items if item.value is not None]
        scale_hint = None
        if values:
            low, high = min(values), max(values)
            padding = max((high - low) * 0.15, abs(high) * 0.02, 10 ** -metric.precision)
            scale_hint = ScaleHint(
                min=round(low - padding, metric.precision),
                max=round(high + padding, metric.precision),
            )
        return MetricCompareResponse(
            metric_code=metric.metric_code,
            metric_name=metric.metric_name,
            observed_at=observed_at,
            items=items,
            total=len(items),
            scale_hint=scale_hint,
        )

    def get_warnings(self, query: AnalysisQuery) -> WarningsResponse:
        snapshot = self.get_snapshot()
        plots_by_id = {plot.plot_id: plot for plot in snapshot.plots}
        issues = snapshot.quality_issues
        if query.metric_code:
            issues = [issue for issue in issues if issue.metric_code == query.metric_code]
        if query.start_date:
            issues = [issue for issue in issues if issue.observed_at and issue.observed_at >= query.start_date]
        if query.end_date:
            issues = [issue for issue in issues if issue.observed_at and issue.observed_at <= query.end_date]
        if query.region:
            issues = [
                issue
                for issue in issues
                if issue.plot_id and plots_by_id[issue.plot_id].region == query.region
            ]

        items: list[WarningItem] = []
        for issue in sorted(issues, key=lambda item: (item.observed_at or date.min, item.plot_code or "")):
            if not issue.plot_id or not issue.plot_code or not issue.metric_code or not issue.observed_at:
                continue
            plot = plots_by_id[issue.plot_id]
            metric = get_metric_by_code(issue.metric_code)
            items.append(
                WarningItem(
                    warning_id=issue.issue_id,
                    scenario_id=issue.scenario_id,
                    warning_type=issue.issue_type,
                    severity=issue.severity,
                    plot_id=issue.plot_id,
                    plot_code=issue.plot_code,
                    plot_name=plot.plot_name,
                    region=plot.region,
                    metric_code=issue.metric_code,
                    metric_name=metric.metric_name if metric else issue.metric_code,
                    observed_at=issue.observed_at,
                    value=issue.value,
                    message=issue.message,
                )
            )
        return WarningsResponse(items=items, total=len(items), filters=query)

    def _load_snapshot(self) -> MvpDataSnapshot:
        bundle = build_mock_bundle()
        return MvpDataSnapshot(
            metrics=list(METRIC_DICTIONARY),
            plots=bundle.plots,
            observations=bundle.daily_values,
            observation_batches=bundle.observation_batches,
            data_sources=bundle.data_sources,
            quality_issues=bundle.quality_issues,
            devices=bundle.devices,
            growth_stages=bundle.growth_stages,
            farm_events=bundle.farm_events,
        )

    def _filter_observations(
        self,
        *,
        plot_id: str | None = None,
        metric_code: str | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[DailyMetricValue]:
        records = self.get_snapshot().observations
        if plot_id:
            records = [record for record in records if record.plot_id == plot_id]
        if metric_code:
            records = [record for record in records if record.metric_code == metric_code]
        if start_date:
            records = [record for record in records if record.observed_at >= start_date]
        if end_date:
            records = [record for record in records if record.observed_at <= end_date]
        return records

    def _latest_observations_by_plot(
        self,
        *,
        metric_code: str | None,
        observed_at: date | None,
    ) -> dict[str, DailyMetricValue]:
        records = self._filter_observations(metric_code=metric_code)
        if observed_at:
            records = [record for record in records if record.observed_at == observed_at]

        latest_by_plot: dict[str, DailyMetricValue] = {}
        for record in records:
            current = latest_by_plot.get(record.plot_id)
            if current is None or _observation_sort_key(record) > _observation_sort_key(current):
                latest_by_plot[record.plot_id] = record
        return latest_by_plot

    def _latest_observations_by_metric(
        self,
        observations: list[DailyMetricValue],
    ) -> list[DailyMetricValue]:
        latest_by_metric: dict[str, DailyMetricValue] = {}
        for record in observations:
            current = latest_by_metric.get(record.metric_code)
            if current is None or _observation_sort_key(record) > _observation_sort_key(current):
                latest_by_metric[record.metric_code] = record
        return [latest_by_metric[metric_code] for metric_code in sorted(latest_by_metric)]

    def _plot_feature(
        self,
        plot: Plot,
        observation: DailyMetricValue | None,
        metric: Metric | None,
    ) -> dict:
        properties = {
            "plot_id": plot.plot_id,
            "plot_code": plot.plot_code,
            "plot_name": plot.plot_name,
            "region": plot.region,
            "status": plot.status,
            "metric_code": observation.metric_code if observation else metric.metric_code if metric else None,
            "value": observation.value if observation else None,
            "unit": observation.unit if observation else metric.unit if metric else None,
            "observed_at": observation.observed_at.isoformat() if observation else None,
            "quality_flag": observation.quality_flag if observation else "missing",
            "fill_color": _fill_color(observation),
            "batch_id": observation.batch_id if observation else None,
            "data_source_id": observation.data_source_id if observation else None,
        }
        return {"type": "Feature", "geometry": plot.geometry, "properties": properties}

    def _snapshot_from_observation(self, record: DailyMetricValue) -> PlotMetricSnapshot:
        metric = get_metric_by_code(record.metric_code)
        metric_name = metric.metric_name if metric else record.metric_code
        return PlotMetricSnapshot(
            metric_code=record.metric_code,
            metric_name=metric_name,
            value=record.value,
            unit=record.unit,
            observed_at=record.observed_at,
            quality_flag=record.quality_flag,
            batch_id=record.batch_id,
            data_source_id=record.data_source_id,
        )

    def _series_point(self, record: DailyMetricValue) -> SeriesPoint:
        return SeriesPoint(
            observed_at=record.observed_at,
            value=record.value,
            value_min=record.value_min,
            value_max=record.value_max,
            quality_flag=record.quality_flag,
            batch_id=record.batch_id,
            data_source_id=record.data_source_id,
        )

    def _region_status(self, snapshot: MvpDataSnapshot) -> list[RegionStatus]:
        regions = sorted({plot.region for plot in snapshot.plots if plot.region})
        result = []
        for region in regions:
            region_plots = [plot for plot in snapshot.plots if plot.region == region]
            plot_ids = {plot.plot_id for plot in region_plots}
            warning_count = sum(
                1 for issue in snapshot.quality_issues if issue.plot_id in plot_ids
            )
            result.append(
                RegionStatus(
                    region=region,
                    plot_count=len(region_plots),
                    warning_count=warning_count,
                )
            )
        return result


_default_store = MvpDataStore()


def get_default_store() -> MvpDataStore:
    return _default_store


def _quality_counts(observations: list[DailyMetricValue]) -> dict[str, int]:
    return {
        flag: sum(1 for record in observations if record.quality_flag == flag)
        for flag in QUALITY_FLAG_ORDER
    }


def _observation_sort_key(record: DailyMetricValue) -> tuple:
    return (record.observed_at, record.batch_id)


def _fill_color(observation: DailyMetricValue | None) -> str:
    if observation is None or observation.value is None:
        return NO_DATA_COLOR
    if observation.quality_flag == "missing":
        return MISSING_COLOR
    if observation.quality_flag in {"outlier", "drift"}:
        return OUTLIER_COLOR
    if observation.quality_flag == "error":
        return ERROR_COLOR
    return NORMAL_COLOR
