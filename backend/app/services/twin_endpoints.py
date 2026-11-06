"""v2 新增接口的业务逻辑：设备、气象、生育期、时间轴、农事事件、智能提醒、趋势对比。"""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime

from app.core.metric_dictionary import get_metric_by_code
from app.schemas.mvp_api import MetricSeries, PlotSeriesQuery
from app.schemas.twin_api import (
    DeviceDetailResponse,
    DevicesResponse,
    EvidenceReading,
    FarmEventsQuery,
    FarmEventsResponse,
    GddPoint,
    GrowthStagesResponse,
    PlotTrend,
    RangeQuery,
    ReminderDayCount,
    ReminderDetailResponse,
    ReminderRulesResponse,
    RemindersQuery,
    RemindersResponse,
    TimelineQuery,
    TimelineResponse,
    TrendCompareQuery,
    TrendCompareResponse,
    WeatherSeriesResponse,
)
from app.services import twin_queries
from app.services.mock import build_mock_bundle, config
from app.services.mvp_data import MvpDataStore
from app.services.reminder_rules import RULES, RULES_BY_CODE
from app.services.reminders import build_default_reminders, reminders_active_on

ROUTINE_EVENT_TYPES = {"irrigation", "drainage"}


def _default_day(day: date | None) -> date:
    return day or config.DEFAULT_DATE


def list_devices(day: date | None) -> DevicesResponse:
    target = _default_day(day)
    devices = twin_queries.device_states(target)
    return DevicesResponse(items=devices, total=len(devices), as_of=twin_queries.end_of_day(target))


def get_device(device_id: str, day: date | None) -> DeviceDetailResponse | None:
    target = _default_day(day)
    device = next((item for item in twin_queries.device_states(target) if item.device_id == device_id), None)
    if device is None:
        return None
    moment = twin_queries.end_of_day(target)
    seen = [item for item in build_mock_bundle().device_last_seen[device_id] if item <= moment]
    start = datetime.combine(config.SEASON_START, datetime.min.time(), tzinfo=config.TZ)
    expected = int((moment - start).total_seconds() // 3600) + 1
    return DeviceDetailResponse(
        device=device,
        as_of=moment,
        uptime_ratio=round(len(seen) / expected, 4) if expected else 0.0,
        offline_hours=max(0, expected - len(seen)),
    )


def weather_series(store: MvpDataStore, query: RangeQuery) -> WeatherSeriesResponse:
    first_plot = store.get_snapshot().plots[0]
    series: list[MetricSeries] = []
    for metric_code in config.WEATHER_METRICS:
        response = store.get_plot_series(
            first_plot.plot_id,
            PlotSeriesQuery(
                metric_code=metric_code,
                start_date=query.start_date,
                end_date=query.end_date,
                granularity=query.granularity,
            ),
        )
        series.extend(response.series)
    return WeatherSeriesResponse(device_id=config.WEATHER_STATION_ID, granularity=query.granularity, series=series)


def growth_stages(store: MvpDataStore, plot_id: str) -> GrowthStagesResponse | None:
    plot = store.get_plot(plot_id)
    if plot is None:
        return None
    bundle = build_mock_bundle()
    records = [record for record in bundle.growth_stages if record.plot_id == plot_id]
    gdd = bundle.growth[plot.plot_code].gdd
    heading, maturity = twin_queries.expected_dates(plot.plot_code)
    return GrowthStagesResponse(
        plot_id=plot.plot_id,
        plot_code=plot.plot_code,
        transplant_date=plot.transplant_date,
        records=records,
        thresholds={code: round(value) for code, value in bundle.stage_thresholds.items()},
        accumulated_temperature=[GddPoint(date=day, value=round(value)) for day, value in sorted(gdd.items())],
        expected_heading_date=heading,
        expected_maturity_date=maturity,
    )


def timeline(query: TimelineQuery) -> TimelineResponse:
    bundle = build_mock_bundle()
    days = twin_queries.season_days(query.start_date, query.end_date)
    baseline_id = config.plot_id("A01")
    plot_events = query.plot_id
    events = [
        event for event in bundle.farm_events
        if days[0] <= event.started_at.date() <= days[-1]
        and (
            event.plot_id is None
            or (plot_events and event.plot_id == plot_events)
            or (not plot_events and event.event_type not in ROUTINE_EVENT_TYPES)
        )
    ]
    reminders = build_default_reminders()
    counts = []
    for day in days:
        active = [
            item for item in reminders_active_on(reminders, day)
            if not query.plot_id or query.plot_id in item.affected_plot_ids
        ]
        counts.append(ReminderDayCount(date=day, total=len(active), by_level=dict(Counter(item.level for item in active))))
    return TimelineResponse(
        start_date=days[0],
        end_date=days[-1],
        default_date=config.DEFAULT_DATE,
        baseline_plot_id=baseline_id,
        baseline_stages=[record for record in bundle.growth_stages if record.plot_id == baseline_id],
        plot_stages=[record for record in bundle.growth_stages if query.plot_id and record.plot_id == query.plot_id],
        events=events,
        reminder_counts=counts,
    )


def farm_events(query: FarmEventsQuery) -> FarmEventsResponse:
    items = build_mock_bundle().farm_events
    if query.plot_id:
        items = [item for item in items if item.plot_id in {query.plot_id, None}]
    if query.event_type:
        items = [item for item in items if item.event_type == query.event_type]
    if query.start_date:
        items = [item for item in items if item.started_at.date() >= query.start_date]
    if query.end_date:
        items = [item for item in items if item.started_at.date() <= query.end_date]
    return FarmEventsResponse(items=items, total=len(items))


def list_reminders(query: RemindersQuery) -> RemindersResponse:
    items = list(build_default_reminders())
    if query.date:
        items = reminders_active_on(items, query.date)
    if query.category:
        items = [item for item in items if item.category == query.category]
    if query.level:
        items = [item for item in items if item.level == query.level]
    if query.plot_id:
        items = [item for item in items if query.plot_id in item.affected_plot_ids]
    if query.start_date:
        items = [item for item in items if item.triggered_at.date() >= query.start_date]
    if query.end_date:
        items = [item for item in items if item.triggered_at.date() <= query.end_date]
    if query.status:
        reference = twin_queries.end_of_day(_default_day(query.date))
        def is_open(item) -> bool:
            return item.triggered_at <= reference and (item.resolved_at is None or item.resolved_at > reference)
        items = [item for item in items if is_open(item) == (query.status == "open")]
    items.sort(key=lambda item: item.triggered_at, reverse=True)
    by_category, by_level = twin_queries.count_reminders(items)
    return RemindersResponse(items=items, total=len(items), by_category=by_category, by_level=by_level)


def reminder_detail(reminder_id: str) -> ReminderDetailResponse | None:
    reminder = next((item for item in build_default_reminders() if item.reminder_id == reminder_id), None)
    if reminder is None:
        return None
    index = twin_queries.observation_by_id()
    readings = []
    for observation_id in reminder.evidence.observation_ids:
        record = index.get(observation_id)
        if record is None:
            continue
        readings.append(EvidenceReading(
            observation_id=record.id,
            metric_code=record.metric_code,
            observed_time=record.observed_at,
            value=record.value,
            unit=record.unit,
            quality_flag=record.quality_flag,
        ))
    return ReminderDetailResponse(reminder=reminder, rule=RULES_BY_CODE[reminder.rule_code], evidence_readings=readings)


def reminder_rules() -> ReminderRulesResponse:
    return ReminderRulesResponse(items=list(RULES), total=len(RULES))


def trend_compare(store: MvpDataStore, query: TrendCompareQuery) -> TrendCompareResponse:
    metric_code = query.metric_code or "water_level"
    metric = get_metric_by_code(metric_code)
    plots = store.get_snapshot().plots
    if query.plot_ids:
        wanted = {item.strip() for item in query.plot_ids.split(",") if item.strip()}
        plots = [plot for plot in plots if plot.plot_id in wanted or plot.plot_code in wanted]
    items = []
    for plot in plots:
        response = store.get_plot_series(
            plot.plot_id,
            PlotSeriesQuery(
                metric_code=metric_code,
                start_date=query.start_date,
                end_date=query.end_date,
                granularity=query.granularity,
            ),
        )
        if response and response.series:
            items.append(PlotTrend(plot_id=plot.plot_id, plot_code=plot.plot_code, region=plot.region, series=response.series[0]))
    return TrendCompareResponse(
        metric_code=metric.metric_code,
        metric_name=metric.metric_name,
        unit=metric.unit,
        granularity=query.granularity,
        items=items,
    )
