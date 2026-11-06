"""Mock 数据 v2：验证 docs/IMPORT_GUIDE.md 中的选址、农时、地块性格与数据治理规则确实体现在数据里。"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta

import pytest

from app.core.metric_dictionary import get_metric_by_code, get_metric_codes
from app.services.mock import build_mock_bundle, config, device_states_at


@pytest.fixture(scope="module")
def bundle():
    return build_mock_bundle()


@pytest.fixture(scope="module")
def daily(bundle):
    table: dict[tuple[str, str], dict[date, object]] = defaultdict(dict)
    for record in bundle.daily_values:
        table[(record.plot_code, record.metric_code)][record.observed_at] = record
    return table


@pytest.fixture(scope="module")
def hourly(bundle):
    table: dict[tuple[str, str], list] = defaultdict(list)
    for record in bundle.observations:
        owner = record.plot_code or record.device_id
        table[(owner, record.metric_code)].append(record)
    return table


def _stage_start(bundle, plot_code: str, stage_code: str) -> date:
    return next(
        record.start_date
        for record in bundle.growth_stages
        if record.plot_code == plot_code and record.stage_code == stage_code
    )


def _longest_run(flags: list[bool]) -> int:
    best = current = 0
    for flag in flags:
        current = current + 1 if flag else 0
        best = max(best, current)
    return best


# ---------- 场景与地块 ----------

def test_scenario_covers_single_season_with_default_playback_date(bundle):
    scenario = bundle.scenario
    assert scenario.data_mode == "mock"
    assert scenario.date_range.start_date == date(2025, 5, 20)
    assert scenario.date_range.end_date == date(2025, 9, 30)
    assert scenario.default_date == date(2025, 7, 22)
    assert "模拟" in scenario.crop


def test_plots_sit_on_paddy_location_with_profile_fields(bundle):
    assert [plot.plot_code for plot in bundle.plots] == ["A01", "A02", "A03", "A04", "B01", "B02", "B03", "B04"]
    for plot in bundle.plots:
        ring = plot.geometry["coordinates"][0]
        assert ring[0] == ring[-1]
        for lon, lat in ring:
            assert 124.812 < lon < 124.818
            assert 45.009 < lat < 45.0135
        assert 5 < plot.area_mu < 10
        assert "模拟" in plot.variety_name
        assert plot.device_ids == [config.field_node_id(plot.plot_code)]
    assert {plot.region for plot in bundle.plots} == {"试验一区", "试验二区"}
    b03 = next(plot for plot in bundle.plots if plot.plot_code == "B03")
    assert b03.transplant_date == date(2025, 5, 25)


def test_devices_include_one_node_per_plot_and_one_weather_station(bundle):
    types = [device.device_type for device in bundle.devices]
    assert types.count("field_node") == 8
    assert types.count("weather_station") == 1
    station = next(device for device in bundle.devices if device.device_type == "weather_station")
    assert set(station.metric_codes) == {"air_temperature", "air_humidity", "rainfall"}


# ---------- 数据治理 ----------

def test_every_observation_is_traceable_to_dictionary_batch_and_source(bundle):
    metric_codes = set(get_metric_codes())
    batch_ids = {batch.batch_id for batch in bundle.observation_batches}
    source_ids = {source.data_source_id for source in bundle.data_sources}
    for record in bundle.observations:
        assert record.metric_code in metric_codes
        assert record.batch_id in batch_ids
        assert record.data_source_id in source_ids
        assert record.observed_at.tzinfo is not None
    for record in bundle.daily_values:
        assert record.metric_code in metric_codes
        assert record.batch_id in batch_ids


def test_all_sources_are_labelled_as_mock_or_derived(bundle):
    for source in bundle.data_sources:
        assert source.source_type in {"generated_boundary", "mock_sensor", "mock_weather", "mock_survey", "mock_lab", "mock_record", "derived"}
    assert any("非真实" in batch.description for batch in bundle.observation_batches)


def test_sensor_metrics_are_hourly_for_the_whole_season(hourly):
    hours = len(config.season_days()) * 24
    for code in ("A01", "B04"):
        for metric_code in config.FIELD_NODE_METRICS:
            assert len(hourly[(code, metric_code)]) == hours
    for metric_code in config.WEATHER_METRICS:
        assert len(hourly[(config.WEATHER_STATION_ID, metric_code)]) == hours


def test_weather_daily_values_are_expanded_to_every_plot(daily):
    for code in ("A01", "B03"):
        assert len(daily[(code, "air_temperature")]) == len(config.season_days())


def test_non_normal_readings_are_all_covered_by_quality_issues(bundle):
    issues = bundle.quality_issues
    for record in bundle.observations:
        if record.quality_flag == "normal":
            continue
        assert any(
            issue.plot_code == record.plot_code
            and issue.metric_code == record.metric_code
            and issue.issue_type == record.quality_flag
            and issue.started_at <= record.observed_at <= issue.ended_at
            for issue in issues
        ), record.id


def test_daily_aggregation_keeps_worst_flag_and_skips_outliers(daily):
    spike_day = daily[("B01", "water_level")][date(2025, 8, 20)]
    assert spike_day.quality_flag == "outlier"
    assert spike_day.value < 10  # 毛刺不进入日均值
    offline_day = daily[("A03", "water_level")][date(2025, 7, 11)]
    assert offline_day.value is None
    assert offline_day.quality_flag == "missing"
    rain_day = daily[("A01", "rainfall")][date(2025, 7, 25)]
    assert rain_day.value >= 50  # 降水按日求和


def test_generation_is_deterministic():
    first = build_mock_bundle()
    build_mock_bundle.cache_clear()
    second = build_mock_bundle()
    assert [record.value for record in first.daily_values[:500]] == [record.value for record in second.daily_values[:500]]


# ---------- 农时与气象 ----------

def test_baseline_plot_follows_calendar_exactly(bundle):
    for stage_code, _, start in config.STAGES:
        assert _stage_start(bundle, "A01", stage_code) == start


def test_cold_spell_and_storm_exist_in_weather(bundle):
    for offset in range(4):
        assert bundle.weather.daily_mean_temperature[date(2025, 7, 18) + timedelta(days=offset)] < 17
    assert bundle.weather.daily_rainfall[date(2025, 7, 25)] >= 60


# ---------- 地块性格 ----------

def test_a01_control_plot_stays_within_targets(bundle):
    water = bundle.water["A01"]
    below = [level < low for level, (_, low, _) in zip(water.levels, water.targets)]
    assert _longest_run(below) < 6


def test_a02_repeatedly_drops_below_lower_bound_in_booting_stage(bundle):
    water = bundle.water["A02"]
    flags = [
        code == "jointing_booting" and level < low
        for level, (code, low, _) in zip(water.levels, water.targets)
    ]
    assert _longest_run(flags) >= 6
    runs = 0
    previous = False
    for flag in flags:
        if flag and not previous:
            runs += 1
        previous = flag
    assert runs >= 3
    assert not any(event.event_type == "deep_water_protection" for event in bundle.farm_events if event.plot_code == "A02")


def test_a03_node_offline_window_has_no_readings(hourly):
    start, end = config.A03_OFFLINE
    window = [record for record in hourly[("A03", "water_level")] if start <= record.observed_at <= end]
    assert len(window) == 56
    assert all(record.value is None and record.quality_flag == "missing" for record in window)


def test_a03_device_is_offline_during_window_and_online_after_maintenance(bundle):
    during = device_states_at(bundle.device_last_seen, datetime(2025, 7, 11, 12, tzinfo=config.TZ))
    after = device_states_at(bundle.device_last_seen, datetime(2025, 7, 12, 18, tzinfo=config.TZ))
    status = lambda devices: next(device.status for device in devices if device.device_code == "FN-A03")  # noqa: E731
    assert status(during) == "offline"
    assert status(after) == "online"


def test_a04_leads_growth_and_stage(bundle, daily):
    assert _stage_start(bundle, "A04", "heading_flowering") < _stage_start(bundle, "A01", "heading_flowering")
    day = date(2025, 7, 20)
    others = [daily[(code, "crop_growth")][day].value for code in ("A01", "A03", "B01", "B04")]
    assert daily[("A04", "crop_growth")][day].value > max(others)


def test_b01_has_single_water_level_spike(hourly):
    spikes = [record for record in hourly[("B01", "water_level")] if record.quality_flag == "outlier"]
    assert len(spikes) == 1
    assert spikes[0].observed_at == config.B01_SPIKE_AT
    assert spikes[0].value > 40


def test_b02_stays_wet_in_drying_window_and_after_cold_spell(bundle):
    water = bundle.water["B02"]
    wet_in_drying = [
        code == "mid_season_drying" and level > 1
        for level, (code, _, _) in zip(water.levels, water.targets)
    ]
    assert _longest_run(wet_in_drying) >= 24
    flooded = [level > high + 5 for level, (_, _, high) in zip(water.levels, water.targets)]
    assert _longest_run(flooded) >= 12


def test_b03_transplanted_late_and_lags_baseline_by_four_days(bundle):
    lag = _stage_start(bundle, "B03", "jointing_booting") - _stage_start(bundle, "A01", "jointing_booting")
    assert lag >= timedelta(days=4)
    assert not any(record.plot_code == "B03" and record.observed_at.date() < date(2025, 5, 25)
                   for record in bundle.observations if record.metric_code == "crop_growth")


def test_b04_water_temperature_drifts_then_recovers(hourly):
    start, end = config.B04_DRIFT
    drifted = [record for record in hourly[("B04", "water_temperature")] if record.quality_flag == "drift"]
    assert drifted[0].observed_at == start
    assert drifted[-1].observed_at == end
    neighbour = {record.observed_at: record.value for record in hourly[("B01", "water_temperature")]}
    first_gap = drifted[0].value - neighbour[drifted[0].observed_at]
    last_gap = drifted[-1].value - neighbour[drifted[-1].observed_at]
    assert last_gap - first_gap > 3


def test_default_date_water_levels_show_clear_spatial_differences(daily):
    day = config.DEFAULT_DATE
    values = [daily[(code, "water_level")][day].value for code in ("A01", "A02", "A03", "A04", "B01", "B02", "B03", "B04")]
    assert max(values) - min(values) >= 8
    assert len({round(value / 2) for value in values}) >= 3


def test_farm_events_cover_key_operations(bundle):
    types = {event.event_type for event in bundle.farm_events}
    assert {
        "transplant",
        "irrigation",
        "drainage",
        "mid_season_drying",
        "deep_water_protection",
        "fertilization",
        "field_inspection",
        "sensor_maintenance",
        "final_drainage",
        "ridge_repair",
    } <= types
    assert all("用量" not in event.description or "不含" in event.description for event in bundle.farm_events)


def test_quality_issues_are_grouped_episodes(bundle):
    kinds = sorted((issue.plot_code, issue.metric_code, issue.issue_type) for issue in bundle.quality_issues)
    assert kinds == [
        ("A03", "soil_moisture", "missing"),
        ("A03", "soil_temperature", "missing"),
        ("A03", "water_level", "missing"),
        ("A03", "water_temperature", "missing"),
        ("B01", "water_level", "outlier"),
        ("B04", "water_temperature", "drift"),
    ]
    assert all(get_metric_by_code(issue.metric_code) for issue in bundle.quality_issues)
