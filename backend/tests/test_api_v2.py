"""WP3 API v2：扩展的现有接口与新增接口。"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.mvp import get_mvp_data_store
from app.main import app
from app.services.color_scale import NO_DATA_COLOR, build_stops, color_for
from app.core.metric_dictionary import get_metric_by_code
from app.services.mvp_data import MvpDataStore

PLOT = "demo-ricefield-2025-{}".format


@pytest.fixture(scope="module")
def client() -> TestClient:
    store = MvpDataStore()
    app.dependency_overrides[get_mvp_data_store] = lambda: store
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def get(client: TestClient, path: str) -> dict:
    response = client.get(path)
    assert response.status_code == 200, response.text
    return response.json()


# ---------- 色阶 ----------

def test_color_scale_interpolates_and_handles_no_data():
    water = get_metric_by_code("water_level")
    stops = build_stops(water, [])
    assert stops[0] == (-20.0, "#8A6A3F")
    assert color_for(0, stops) == "#EEF0E6"
    assert color_for(100, stops) == "#2B7FB8"
    assert color_for(None, stops) == NO_DATA_COLOR
    growth = build_stops(get_metric_by_code("crop_growth"), [0.2, 0.9])
    assert growth[0][0] == 0.2 and growth[-1][0] == 0.9


# ---------- 扩展的现有接口 ----------

def test_overview_reports_playback_state(client):
    body = get(client, "/api/scenarios/demo-ricefield-2025/overview")
    assert body["as_of_date"] == body["default_date"] == "2025-07-22"
    assert body["season"] == {"start": "2025-05-20", "end": "2025-09-30", "crop": "寒地单季粳稻（模拟）"}
    assert body["baseline_stage"]["stage_code"] == "jointing_booting"
    assert body["device_summary"] == {"total": 9, "online": 9, "offline": 0}
    # 07-22：A02 W01、全场冷害 E01、B03 G02；B02 排水不畅在退水期结束后（07-23）才触发 W04
    assert body["reminder_summary"]["open"] == 3
    assert set(body["reminder_summary"]["by_category"]) == {"water", "environment", "growth_stage"}

    offline_day = get(client, "/api/scenarios/demo-ricefield-2025/overview?date=2025-07-11")
    assert offline_day["device_summary"]["offline"] == 1
    assert "device" in offline_day["reminder_summary"]["by_category"]


def test_map_layer_uses_value_color_ramp_and_reminder_stats(client):
    body = get(client, "/api/map/layers?metric_code=water_level&observed_at=2025-07-22")
    legend = body["legend"]
    assert legend["type"] == "continuous"
    assert legend["min"] == -20 and legend["max"] == 15
    assert len(legend["color_stops"]) == 5
    props = {f["properties"]["plot_code"]: f["properties"] for f in body["layers"][0]["feature_collection"]["features"]}
    assert len({p["fill_color"] for p in props.values()}) >= 5
    assert props["A02"]["value"] < props["A01"]["value"] < props["B02"]["value"]
    # 只统计地块级提醒：A02 的 W01；场景级冷害提醒不逐块高亮
    assert props["A02"]["open_reminder_count"] == 1
    assert props["A02"]["max_reminder_level"] == "warning"
    assert props["A01"]["open_reminder_count"] == 0
    # 深水护胎结束后 24 小时退水期：07-22 正午上限从 20 cm 降到 13 cm，B02 尚未触发 W04
    assert props["B02"]["max_reminder_level"] is None
    assert (props["A01"]["target_min"], props["A01"]["target_max"]) == (2.0, 13.0)
    next_day = get(client, "/api/map/layers?metric_code=water_level&observed_at=2025-07-23")
    props_next = {f["properties"]["plot_code"]: f["properties"] for f in next_day["layers"][0]["feature_collection"]["features"]}
    assert props_next["B02"]["max_reminder_level"] == "attention"
    assert props_next["A01"]["target_max"] == 6.0
    assert props["B03"]["stage_code"] == "jointing_booting"
    assert props["A01"]["value_min"] <= props["A01"]["value"] <= props["A01"]["value_max"]
    # 水位图层附带当日目标区间，与地块水位序列的目标带一致
    band = get(client, f"/api/plots/{PLOT('A02')}/series?metric_code=water_level&start_date=2025-07-22&end_date=2025-07-22")
    a02_band = band["series"][0]["target_band"][0]
    assert (props["A02"]["target_min"], props["A02"]["target_max"]) == (a02_band["min"], a02_band["max"])
    assert props["A02"]["target_name"] == "拔节孕穗期"
    other = get(client, "/api/map/layers?metric_code=air_temperature&observed_at=2025-07-22")
    assert "target_min" not in other["layers"][0]["feature_collection"]["features"][0]["properties"]

    missing = get(client, "/api/map/layers?metric_code=water_level&observed_at=2025-07-11")
    a03 = next(f["properties"] for f in missing["layers"][0]["feature_collection"]["features"] if f["properties"]["plot_code"] == "A03")
    assert a03["value"] is None and a03["fill_color"] == NO_DATA_COLOR


def test_plot_summary_supports_playback_date_and_growth_fields(client):
    body = get(client, f"/api/plots/{PLOT('B03')}/summary?date=2025-07-22")
    assert body["as_of_date"] == "2025-07-22"
    assert body["current_stage"] == "jointing_booting"
    assert body["expected_heading_date"] == "2025-08-06"
    assert max(item["observed_at"] for item in body["latest_observations"]) == "2025-07-22"


def test_series_supports_hourly_granularity_and_water_target_band(client):
    daily = get(client, f"/api/plots/{PLOT('A02')}/series?metric_code=water_level&start_date=2025-07-20&end_date=2025-07-22")
    series = daily["series"][0]
    assert len(series["points"]) == 3
    assert series["points"][0]["value_min"] is not None
    assert [band["min"] for band in series["target_band"]] == [2.0, 2.0, 2.0]

    hourly = get(client, f"/api/plots/{PLOT('A02')}/series?metric_code=water_level&start_date=2025-07-22&end_date=2025-07-22&granularity=hour")
    points = hourly["series"][0]["points"]
    assert len(points) == 24
    assert points[0]["observed_time"].startswith("2025-07-22T00:00")

    weather = get(client, f"/api/plots/{PLOT('A01')}/series?metric_code=air_temperature&start_date=2025-07-19&end_date=2025-07-19&granularity=hour")
    assert len(weather["series"][0]["points"]) == 24
    assert weather["series"][0]["target_band"] is None


def test_metric_compare_returns_scale_hint_tighter_than_zero_based_axis(client):
    body = get(client, "/api/analysis/metric-compare?metric_code=crop_growth")
    values = [item["value"] for item in body["items"]]
    hint = body["scale_hint"]
    assert 0 < hint["min"] < min(values) and max(values) < hint["max"]


# ---------- 新增接口 ----------

def test_devices_and_device_detail(client):
    devices = get(client, "/api/devices?date=2025-07-11")
    assert devices["total"] == 9
    a03 = next(item for item in devices["items"] if item["device_code"] == "FN-A03")
    assert a03["status"] == "offline"
    detail = get(client, "/api/devices/demo-ricefield-2025-FN-A03?date=2025-07-12")
    assert detail["device"]["status"] == "online"
    assert detail["offline_hours"] == 56
    assert client.get("/api/devices/not-found").json()["detail"] == "未找到设备：not-found"


def test_weather_series_returns_three_station_metrics(client):
    body = get(client, "/api/weather/series?start_date=2025-07-17&end_date=2025-07-22")
    assert body["device_id"] == "demo-ricefield-2025-WS-01"
    codes = {series["metric_code"]: series for series in body["series"]}
    assert set(codes) == {"air_temperature", "air_humidity", "rainfall"}
    temperatures = {point["observed_at"]: point["value"] for point in codes["air_temperature"]["points"]}
    assert temperatures["2025-07-19"] < 17 < temperatures["2025-07-17"]


def test_growth_stages_include_gdd_curve_and_expected_dates(client):
    body = get(client, f"/api/plots/{PLOT('B03')}/growth-stages")
    assert body["transplant_date"] == "2025-05-25"
    assert [record["stage_code"] for record in body["records"]][0] == "recovering"
    assert body["expected_maturity_date"] == "2025-09-29"
    assert body["accumulated_temperature"][0]["date"] == "2025-05-25"
    assert body["thresholds"]["heading_flowering"] > body["thresholds"]["jointing_booting"]
    assert client.get("/api/plots/not-found/growth-stages").status_code == 404


def test_timeline_has_stages_key_events_and_daily_reminder_counts(client):
    body = get(client, "/api/scenarios/demo-ricefield-2025/timeline")
    assert len(body["reminder_counts"]) == 134
    assert body["default_date"] == "2025-07-22"
    assert len(body["baseline_stages"]) == 6
    assert not any(event["event_type"] in {"irrigation", "drainage"} for event in body["events"])
    counts = {item["date"]: item["total"] for item in body["reminder_counts"]}
    assert counts["2025-07-22"] == 3

    plot_view = get(client, f"/api/scenarios/demo-ricefield-2025/timeline?plot_id={PLOT('A02')}&start_date=2025-07-01&end_date=2025-07-31")
    assert any(event["event_type"] == "irrigation" for event in plot_view["events"])
    assert plot_view["plot_stages"]


def test_farm_events_filter(client):
    body = get(client, f"/api/farm-events?plot_id={PLOT('A02')}&event_type=ridge_repair")
    assert [item["event_name"] for item in body["items"]] == ["田埂修补"]


def test_reminders_list_filters_and_detail(client):
    active = get(client, "/api/reminders?date=2025-07-22")
    assert active["total"] == 3
    assert active["by_category"] == {"water": 1, "environment": 1, "growth_stage": 1}

    a02 = get(client, f"/api/reminders?plot_id={PLOT('A02')}&category=water")
    assert a02["total"] >= 5 and all(item["category"] == "water" for item in a02["items"])

    rule_list = get(client, "/api/reminders/rules")
    assert rule_list["total"] == 14

    w01 = next(item for item in active["items"] if item["rule_code"] == "W01")
    detail = get(client, f"/api/reminders/{w01['reminder_id']}")
    assert detail["rule"]["rule_code"] == "W01"
    assert detail["evidence_readings"]
    assert all(reading["value"] < 2 for reading in detail["evidence_readings"])
    # 文案写明条件开始时刻：18:00 起低于下限，满 6 小时于 23:00 触发，08:00 解除，共 14 小时
    assert detail["reminder"]["message"] == "A02 田面水位自 07-21 18:00 起低于 2 cm，共 14 小时，最低 0.9 cm。"
    assert client.get("/api/reminders/not-found").status_code == 404


def test_trend_compare_returns_series_per_plot(client):
    body = get(client, "/api/analysis/trend-compare?metric_code=water_level&start_date=2025-07-15&end_date=2025-07-25&plot_ids=A01,B02")
    assert [item["plot_code"] for item in body["items"]] == ["A01", "B02"]
    assert len(body["items"][0]["series"]["points"]) == 11
    assert client.get("/api/analysis/trend-compare?metric_code=maturity_prediction").status_code == 404
