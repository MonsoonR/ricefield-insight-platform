"""组装 Mock 数据 v2：场景、地块、设备、原始观测、日聚合、批次、来源、质量问题、生育期、农事事件。"""

from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from functools import lru_cache

from app.core.metric_dictionary import METRIC_DICTIONARY, get_metric_by_code
from app.schemas.data_model import (
    DailyMetricValue,
    DataQualityIssue,
    DataSource,
    Device,
    FarmEvent,
    GeoPoint,
    GrowthStageRecord,
    MetricObservation,
    ObservationBatch,
    Plot,
    ScenarioDateRange,
    TwinScenario,
)
from app.services.aggregation import aggregate_daily
from app.services.mock import config, geometry
from app.services.mock.growth import (
    PlotGrowth,
    build_plot_growth,
    crop_growth_index,
    lab_baselines,
    lab_values,
    survey_values,
)
from app.services.mock.sensors import Reading, build_field_node_readings, device_battery, device_signal
from app.services.mock.water import WaterResult, simulate_water
from app.services.mock.weather import WeatherSeries, build_weather

OFFLINE_AFTER = timedelta(hours=2)


@dataclass(frozen=True)
class MockDataBundle:
    scenario: TwinScenario
    plots: list[Plot]
    devices: list[Device]
    observations: list[MetricObservation]
    daily_values: list[DailyMetricValue]
    observation_batches: list[ObservationBatch]
    data_sources: list[DataSource]
    quality_issues: list[DataQualityIssue]
    growth_stages: list[GrowthStageRecord]
    farm_events: list[FarmEvent]
    stage_thresholds: dict[str, float]
    # 供规则引擎等后续模块使用的内部结构
    weather: WeatherSeries
    growth: dict[str, PlotGrowth]
    water: dict[str, WaterResult]
    device_last_seen: dict[str, list[datetime]]


@lru_cache(maxsize=1)
def build_mock_bundle() -> MockDataBundle:
    weather = build_weather()
    growth = build_plot_growth(weather)
    water = {code: simulate_water(growth[code], weather) for code in growth}
    node_readings = {code: build_field_node_readings(code, water[code].levels, weather) for code in growth}

    plots = _build_plots()
    observations = _build_observations(weather, growth, water, node_readings)
    metrics = {metric.metric_code: metric for metric in METRIC_DICTIONARY}
    daily_values = aggregate_daily(observations, plots=plots, metrics=metrics)
    quality_issues = _build_quality_issues(node_readings)
    batches = _build_batches(observations, quality_issues)
    device_last_seen = _device_last_seen(node_readings, weather)
    end_moment = datetime.combine(config.SEASON_END, time(23, 0), tzinfo=config.TZ)

    scenario = TwinScenario(
        scenario_id=config.SCENARIO_ID,
        scenario_name=config.SCENARIO_NAME,
        description=config.SCENARIO_DESCRIPTION,
        data_mode="mock",
        plot_count=len(plots),
        metric_count=len(METRIC_DICTIONARY),
        date_range=ScenarioDateRange(start_date=config.SEASON_START, end_date=config.SEASON_END),
        created_at=config.GENERATED_AT,
        default_date=config.DEFAULT_DATE,
        crop=config.CROP_DESCRIPTION,
    )
    return MockDataBundle(
        scenario=scenario,
        plots=plots,
        devices=device_states_at(device_last_seen, end_moment),
        observations=observations,
        daily_values=daily_values,
        observation_batches=batches,
        data_sources=_build_data_sources(),
        quality_issues=quality_issues,
        growth_stages=_build_growth_stages(growth),
        farm_events=_build_farm_events(growth, water),
        stage_thresholds=next(iter(growth.values())).thresholds,
        weather=weather,
        growth=growth,
        water=water,
        device_last_seen=device_last_seen,
    )


def _build_plots() -> list[Plot]:
    plots = []
    for persona in config.PERSONAS:
        plots.append(
            Plot(
                plot_id=config.plot_id(persona.code),
                plot_code=persona.code,
                aliases=[persona.code, f"{persona.region}-{persona.code}"],
                plot_name=f"{persona.region}-{persona.code}",
                region=persona.region,
                geometry=geometry.plot_polygon(persona),
                status="normal",
                area_mu=geometry.plot_area_mu(persona),
                variety_name=config.VARIETY_NAME,
                transplant_date=persona.transplant_date,
                device_ids=[config.field_node_id(persona.code)],
                management_note=f"模拟地块性格：{persona.label}",
            )
        )
    return plots


def _batch_id(source_id: str, day: date) -> str:
    return f"{config.BATCH_PREFIX[source_id]}-{day.strftime('%Y%m%d')}"


def _construct(**kwargs) -> MetricObservation:
    return MetricObservation.model_construct(**kwargs)


def _build_observations(
    weather: WeatherSeries,
    growth: dict[str, PlotGrowth],
    water: dict[str, WaterResult],
    node_readings: dict[str, dict[str, list[Reading]]],
) -> list[MetricObservation]:
    units = {metric.metric_code: metric.unit for metric in METRIC_DICTIONARY}
    observations: list[MetricObservation] = []

    # 气象站（场景级）
    station_series = {
        "air_temperature": weather.air_temperature,
        "air_humidity": weather.air_humidity,
        "rainfall": weather.rainfall,
    }
    for metric_code, values in station_series.items():
        for moment, value in zip(weather.hours, values):
            observations.append(_construct(
                id=f"{config.WEATHER_STATION_ID}-{metric_code}-{moment.strftime('%Y%m%d%H')}",
                plot_id=None,
                plot_code=None,
                device_id=config.WEATHER_STATION_ID,
                metric_code=metric_code,
                value=value,
                unit=units[metric_code],
                observed_at=moment,
                batch_id=_batch_id(config.SOURCE_WEATHER, moment.date()),
                data_source_id=config.SOURCE_WEATHER,
                quality_flag="normal",
            ))

    survey_rng = random.Random(config.RANDOM_SEED + 3)
    lab_rng = random.Random(config.RANDOM_SEED + 5)
    baselines = lab_baselines()
    survey_days = {
        config.SEASON_START + timedelta(days=offset)
        for offset in range(config.SURVEY_INTERVAL_DAYS, (config.SEASON_END - config.SEASON_START).days + 1, config.SURVEY_INTERVAL_DAYS)
    }

    for persona in config.PERSONAS:
        code = persona.code
        plot_id = config.plot_id(code)
        device_id = config.field_node_id(code)
        for metric_code, readings in node_readings[code].items():
            for reading in readings:
                observations.append(_construct(
                    id=f"{plot_id}-{metric_code}-{reading.moment.strftime('%Y%m%d%H')}",
                    plot_id=plot_id,
                    plot_code=code,
                    device_id=device_id,
                    metric_code=metric_code,
                    value=reading.value,
                    unit=units[metric_code],
                    observed_at=reading.moment,
                    batch_id=_batch_id(config.SOURCE_FIELD_NODE, reading.moment.date()),
                    data_source_id=config.SOURCE_FIELD_NODE,
                    quality_flag=reading.quality_flag,
                ))

        plot_growth = growth[code]
        stress_total = 0
        for day in config.season_days():
            stress_total += water[code].stress_hours.get(day, 0)
            if day < persona.transplant_date:
                continue
            penalty = min(0.05, stress_total / 2000)
            value = crop_growth_index(plot_growth, day, penalty, survey_rng)
            observations.append(_construct(
                id=f"{plot_id}-crop_growth-{day.strftime('%Y%m%d')}",
                plot_id=plot_id,
                plot_code=code,
                device_id=None,
                metric_code="crop_growth",
                value=value,
                unit=units["crop_growth"],
                observed_at=datetime.combine(day, time(9, 0), tzinfo=config.TZ),
                batch_id=_batch_id(config.SOURCE_SURVEY, day),
                data_source_id=config.SOURCE_SURVEY,
                quality_flag="normal",
            ))
            observations.append(_construct(
                id=f"{plot_id}-accumulated_temperature-{day.strftime('%Y%m%d')}",
                plot_id=plot_id,
                plot_code=code,
                device_id=None,
                metric_code="accumulated_temperature",
                value=round(plot_growth.gdd[day], 0),
                unit=units["accumulated_temperature"],
                observed_at=datetime.combine(day, time(23, 0), tzinfo=config.TZ),
                batch_id=_batch_id(config.SOURCE_DERIVED, day),
                data_source_id=config.SOURCE_DERIVED,
                quality_flag="normal",
            ))
            if day in survey_days:
                values = survey_values(plot_growth, day, survey_rng)
                for metric_code, survey_value in (values or {}).items():
                    observations.append(_construct(
                        id=f"{plot_id}-{metric_code}-{day.strftime('%Y%m%d')}",
                        plot_id=plot_id,
                        plot_code=code,
                        device_id=None,
                        metric_code=metric_code,
                        value=survey_value,
                        unit=units[metric_code],
                        observed_at=datetime.combine(day, time(9, 30), tzinfo=config.TZ),
                        batch_id=_batch_id(config.SOURCE_SURVEY, day),
                        data_source_id=config.SOURCE_SURVEY,
                        quality_flag="normal",
                    ))
        for round_index, lab_day in enumerate(config.LAB_DATES):
            for metric_code, lab_value in lab_values(baselines[code], round_index, lab_rng).items():
                observations.append(_construct(
                    id=f"{plot_id}-{metric_code}-{lab_day.strftime('%Y%m%d')}",
                    plot_id=plot_id,
                    plot_code=code,
                    device_id=None,
                    metric_code=metric_code,
                    value=lab_value,
                    unit=units[metric_code],
                    observed_at=datetime.combine(lab_day, time(10, 0), tzinfo=config.TZ),
                    batch_id=_batch_id(config.SOURCE_LAB, lab_day),
                    data_source_id=config.SOURCE_LAB,
                    quality_flag="normal",
                ))
    return observations


def _build_quality_issues(node_readings: dict[str, dict[str, list[Reading]]]) -> list[DataQualityIssue]:
    """把连续的非正常读数合并成一条质量问题，不逐小时刷屏。"""
    issues: list[DataQualityIssue] = []
    for persona in config.PERSONAS:
        code = persona.code
        for metric_code, readings in node_readings[code].items():
            run: list[Reading] = []
            for reading in readings + [Reading(readings[-1].moment + timedelta(hours=1), 0.0)]:
                if run and reading.quality_flag != run[0].quality_flag:
                    issues.append(_issue_from_run(persona, metric_code, run))
                    run = []
                if reading.quality_flag != "normal":
                    run.append(reading)
    issues.sort(key=lambda item: (item.started_at, item.plot_code or "", item.metric_code or ""))
    return issues


def _issue_from_run(persona: config.PlotPersona, metric_code: str, run: list[Reading]) -> DataQualityIssue:
    metric = get_metric_by_code(metric_code)
    metric_name = metric.metric_name if metric else metric_code
    unit = metric.unit if metric else ""
    flag = run[0].quality_flag
    start, end = run[0].moment, run[-1].moment
    plot_name = f"{persona.region}-{persona.code}"
    span = f"{start.strftime('%m-%d %H:%M')} 至 {end.strftime('%m-%d %H:%M')}"
    if flag == "missing":
        message = f"{plot_name} 田间节点 FN-{persona.code} 在 {span} 无{metric_name}读数，共 {len(run)} 小时。"
        severity, value = "warning", None
    elif flag == "drift":
        message = f"{plot_name} {metric_name}在 {span} 与相邻节点偏差持续扩大，疑似探头漂移。"
        severity, value = "warning", run[-1].value
    else:
        message = f"{plot_name} {metric_name}在 {start.strftime('%m-%d %H:%M')} 出现 {run[0].value}{unit} 的突变读数，超出合理范围。"
        severity, value = "error", run[0].value
    return DataQualityIssue(
        issue_id=f"issue-{persona.code}-{metric_code}-{flag}-{start.strftime('%Y%m%d%H')}",
        scenario_id=config.SCENARIO_ID,
        batch_id=_batch_id(config.SOURCE_FIELD_NODE, start.date()),
        data_source_id=config.SOURCE_FIELD_NODE,
        issue_type=flag,
        severity=severity,
        message=message,
        plot_id=config.plot_id(persona.code),
        plot_code=persona.code,
        device_id=config.field_node_id(persona.code),
        metric_code=metric_code,
        observed_at=start.date(),
        started_at=start,
        ended_at=end,
        value=value,
    )


def _build_batches(observations: list[MetricObservation], issues: list[DataQualityIssue]) -> list[ObservationBatch]:
    counts: dict[str, dict[str, int]] = defaultdict(lambda: {"records": 0, "warnings": 0, "errors": 0})
    sources: dict[str, str] = {}
    for record in observations:
        entry = counts[record.batch_id]
        entry["records"] += 1
        if record.quality_flag != "normal":
            entry["warnings"] += 1
        if record.quality_flag in {"outlier", "error"}:
            entry["errors"] += 1
        sources[record.batch_id] = record.data_source_id
    names = {
        config.SOURCE_FIELD_NODE: "田间节点日批次",
        config.SOURCE_WEATHER: "气象站日批次",
        config.SOURCE_SURVEY: "田间调查批次",
        config.SOURCE_LAB: "土壤化验批次",
        config.SOURCE_DERIVED: "派生计算批次",
    }
    batches = []
    for batch_id in sorted(counts):
        entry = counts[batch_id]
        source_id = sources[batch_id]
        day = batch_id.rsplit("-", 1)[-1]
        batches.append(ObservationBatch(
            batch_id=batch_id,
            scenario_id=config.SCENARIO_ID,
            data_source_id=source_id,
            batch_name=f"{names[source_id]} {day[:4]}-{day[4:6]}-{day[6:]}",
            batch_type="simulated",
            generated_at=config.GENERATED_AT,
            status="partial" if entry["warnings"] else "success",
            record_count=entry["records"],
            warning_count=entry["warnings"],
            error_count=entry["errors"],
            description="Mock 数据生成器输出，非真实采集。",
        ))
    return batches


def _build_data_sources() -> list[DataSource]:
    created = config.GENERATED_AT
    return [
        DataSource(
            data_source_id=config.SOURCE_BOUNDARY,
            source_name="程序生成示例地块边界",
            source_type="generated_boundary",
            description="在卫星底图上贴合田埂量取的旋转矩形，代表两片试验区共 8 个演示地块，不对应任何真实权属地块。",
            generation_rule=f"锚点 {config.FIELD_ANCHOR_LON}, {config.FIELD_ANCHOR_LAT}，旋转 {config.FIELD_ROTATION_DEG}°，列宽 {config.FIELD_COLUMN_WIDTH_M} m。",
            created_at=created,
        ),
        DataSource(
            data_source_id=config.SOURCE_FIELD_NODE,
            source_name="模拟田间节点",
            source_type="mock_sensor",
            description="每块地 1 个节点，小时上报水位、水温、土温、土壤含水率；含离线、毛刺、漂移等注入问题。",
            generation_rule="简化水量平衡 + 管理者行为模型，固定随机种子。",
            created_at=created,
        ),
        DataSource(
            data_source_id=config.SOURCE_WEATHER,
            source_name="模拟气象站",
            source_type="mock_weather",
            description="全场 1 个气象站，小时上报气温、空气湿度、降水；含 07-18 至 07-21 冷害过程与 07-25 暴雨。",
            generation_rule="月均温锚点插值 + 日变化 + 降水过程表。",
            created_at=created,
        ),
        DataSource(
            data_source_id=config.SOURCE_SURVEY,
            source_name="模拟田间调查",
            source_type="mock_survey",
            description="长势指数每日一次；株高、叶面积指数、SPAD 每 5 天一次。",
            generation_rule="按有效积温推算的生育进程生成 S 形曲线，叠加地块性格偏移与测量噪声。",
            created_at=created,
        ),
        DataSource(
            data_source_id=config.SOURCE_LAB,
            source_name="模拟土壤化验",
            source_type="mock_lab",
            description="每季 3 次化验，仅作低频参考，不参与提醒。",
            generation_rule="地块基线值 + 季内小幅变化。",
            created_at=created,
        ),
        DataSource(
            data_source_id=config.SOURCE_FARM_RECORD,
            source_name="模拟农事记录",
            source_type="mock_record",
            description="插秧、复水、排水、晒田、深水护胎、追肥、巡查、设备维护、断水落干等事件。",
            generation_rule="由水量平衡模拟和固定日程自动生成。",
            created_at=created,
        ),
        DataSource(
            data_source_id=config.SOURCE_DERIVED,
            source_name="派生计算",
            source_type="derived",
            description="有效积温：自插秧日起累加 max(日均气温 − 10, 0)。",
            generation_rule="基于模拟气象站日均气温。",
            created_at=created,
        ),
    ]


def _build_growth_stages(growth: dict[str, PlotGrowth]) -> list[GrowthStageRecord]:
    records = []
    stage_codes = [code for code, _, _ in config.STAGES]
    for code, plot_growth in growth.items():
        starts = plot_growth.stage_starts
        for index, stage_code in enumerate(stage_codes):
            start = starts.get(stage_code)
            if start is None:
                continue
            next_start = next((starts[c] for c in stage_codes[index + 1:] if c in starts), None)
            records.append(GrowthStageRecord(
                plot_id=config.plot_id(code),
                plot_code=code,
                stage_code=stage_code,
                stage_name=config.STAGE_NAMES[stage_code],
                start_date=start,
                end_date=(next_start - timedelta(days=1)) if next_start else None,
                method="calendar" if stage_code == "recovering" else "gdd",
                gdd_at_start=None if stage_code == "recovering" else round(plot_growth.thresholds[stage_code], 0),
                confidence=0.9 if stage_code == "recovering" else 0.7,
                status="estimated",
            ))
    return records


def _build_farm_events(growth: dict[str, PlotGrowth], water: dict[str, WaterResult]) -> list[FarmEvent]:
    events: list[FarmEvent] = []

    def add(plot_code: str | None, event_type: str, name: str, start: datetime, end: datetime | None, description: str) -> None:
        events.append(FarmEvent(
            event_id=f"event-{plot_code or 'scenario'}-{event_type}-{start.strftime('%Y%m%d%H')}",
            plot_id=config.plot_id(plot_code) if plot_code else None,
            plot_code=plot_code,
            event_type=event_type,
            event_name=name,
            started_at=start,
            ended_at=end,
            description=description,
            data_source_id=config.SOURCE_FARM_RECORD,
        ))

    def at(day: date, hour: int) -> datetime:
        return datetime.combine(day, time(hour, 0), tzinfo=config.TZ)

    for code, plot_growth in growth.items():
        persona = plot_growth.persona
        add(code, "transplant", "插秧", at(persona.transplant_date, 8), at(persona.transplant_date, 17), "机插秧，插后保持浅水层护苗。")
        for fert_day in config.FERTILIZATION_DATES:
            if fert_day >= persona.transplant_date:
                add(code, "fertilization", "追肥", at(fert_day, 7), at(fert_day, 10), "按田间计划追肥（只记录发生，不含用量建议）。")
        window = plot_growth.drying_window()
        if window:
            add(code, "mid_season_drying", "晒田", at(window[0], 6), at(window[1], 18), "分蘖末期够苗后排水晒田。")
        final_start = plot_growth.final_drainage_start()
        if final_start:
            add(code, "final_drainage", "断水落干", at(final_start, 8), None, "成熟前断水落干，便于收获。")
        for item in water[code].events:
            add(code, item.event_type, item.event_name, item.started_at, item.ended_at, item.description)

    for day in config.INSPECTION_DATES:
        add(None, "field_inspection", "田间巡查", at(day, 9), at(day, 11), "全场病虫害与田埂巡查。")
    add("A03", "sensor_maintenance", "设备维护", config.A03_MAINTENANCE_AT, config.A03_MAINTENANCE_AT + timedelta(hours=1), "FN-A03 断电离线，更换电池并恢复上报。")
    add("B04", "sensor_maintenance", "设备维护", config.B04_MAINTENANCE_AT, config.B04_MAINTENANCE_AT + timedelta(hours=1), "FN-B04 水温探头校准。")
    add("A02", "ridge_repair", "田埂修补", config.A02_REPAIR_AT, config.A02_REPAIR_AT + timedelta(hours=3), "修补 A02 田埂渗漏点。")
    events.sort(key=lambda item: (item.started_at, item.plot_code or ""))
    return events


def _device_last_seen(node_readings: dict[str, dict[str, list[Reading]]], weather: WeatherSeries) -> dict[str, list[datetime]]:
    result: dict[str, list[datetime]] = {config.WEATHER_STATION_ID: list(weather.hours)}
    for code, readings in node_readings.items():
        result[config.field_node_id(code)] = [reading.moment for reading in readings["water_level"] if reading.value is not None]
    return result


def device_states_at(device_last_seen: dict[str, list[datetime]], moment: datetime) -> list[Device]:
    """给定时刻的设备状态：超过 2 小时无上报视为离线。"""
    devices: list[Device] = []
    station_lon, station_lat = geometry.weather_station_location()
    seen = [item for item in device_last_seen[config.WEATHER_STATION_ID] if item <= moment]
    last = seen[-1] if seen else None
    devices.append(Device(
        device_id=config.WEATHER_STATION_ID,
        device_code=config.WEATHER_STATION_CODE,
        device_name="气象站",
        device_type="weather_station",
        plot_id=None,
        location=GeoPoint(lon=station_lon, lat=station_lat),
        metric_codes=list(config.WEATHER_METRICS),
        status="online" if last and moment - last <= OFFLINE_AFTER else "offline",
        last_seen_at=last,
        battery_pct=None,
        signal_rssi=device_signal("WS-01", moment),
        data_source_id=config.SOURCE_WEATHER,
    ))
    for persona in config.PERSONAS:
        device_id = config.field_node_id(persona.code)
        seen = [item for item in device_last_seen[device_id] if item <= moment]
        last = seen[-1] if seen else None
        lon, lat = geometry.field_node_location(persona)
        devices.append(Device(
            device_id=device_id,
            device_code=f"FN-{persona.code}",
            device_name=f"{persona.code} 田间节点",
            device_type="field_node",
            plot_id=config.plot_id(persona.code),
            location=GeoPoint(lon=lon, lat=lat),
            metric_codes=list(config.FIELD_NODE_METRICS),
            status="online" if last and moment - last <= OFFLINE_AFTER else "offline",
            last_seen_at=last,
            battery_pct=device_battery(persona.code, moment),
            signal_rssi=device_signal(persona.code, moment),
            data_source_id=config.SOURCE_FIELD_NODE,
        ))
    return devices
