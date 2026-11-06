from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.mvp import get_mvp_data_store
from app.main import app
from app.schemas.mvp_api import MapLayersQuery, PlotSeriesQuery
from app.services.mvp_data import MvpDataStore


@pytest.fixture()
def demo_store(tmp_path: Path) -> MvpDataStore:
    return MvpDataStore(
        geojson_dir=tmp_path / "geojson",
        observations_dir=tmp_path / "observations",
    )


@pytest.fixture()
def client_with_demo_data(demo_store: MvpDataStore) -> TestClient:
    app.dependency_overrides[get_mvp_data_store] = lambda: demo_store
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_scenario_apis_return_default_current_mock_scenario(
    client_with_demo_data: TestClient,
):
    scenarios_response = client_with_demo_data.get("/api/scenarios")
    current_response = client_with_demo_data.get("/api/scenarios/current")
    detail_response = client_with_demo_data.get("/api/scenarios/demo-ricefield-2025")

    assert scenarios_response.status_code == 200
    scenarios = scenarios_response.json()
    assert scenarios["total"] == 1
    assert scenarios["current_scenario_id"] == "demo-ricefield-2025"

    assert current_response.status_code == 200
    current = current_response.json()
    assert current["scenario_id"] == "demo-ricefield-2025"
    assert current["data_mode"] == "mock"
    assert current["plot_count"] == 8
    assert current["metric_count"] == 18
    assert current["date_range"] == {"start_date": "2025-05-20", "end_date": "2025-09-30"}
    assert current["default_date"] == "2025-07-20"

    assert detail_response.status_code == 200
    assert detail_response.json() == current


def test_existing_twin_apis_accept_scenario_id_and_reject_unknown_scenario(
    client_with_demo_data: TestClient,
):
    explicit_metrics = client_with_demo_data.get("/api/metrics?scenario_id=demo-ricefield-2025")
    default_metrics = client_with_demo_data.get("/api/metrics")
    explicit_plots = client_with_demo_data.get("/api/plots?scenario_id=demo-ricefield-2025")
    unknown_scenario = client_with_demo_data.get("/api/plots?scenario_id=not-found")

    assert explicit_metrics.status_code == 200
    assert explicit_metrics.json() == default_metrics.json()
    water_level = next(item for item in default_metrics.json()["items"] if item["metric_code"] == "water_level")
    assert water_level["stage_ranges"]["jointing_booting"] == {"min": 2.0, "max": 6.0}

    assert explicit_plots.status_code == 200
    plots = explicit_plots.json()
    assert plots["total"] == 8
    assert plots["items"][0]["area_mu"] > 0
    assert plots["items"][0]["transplant_date"] == "2025-05-20"

    assert unknown_scenario.status_code == 404
    assert unknown_scenario.json()["detail"] == "未找到场景：not-found"


def test_local_data_layer_serves_daily_aggregates_of_mock_bundle(
    demo_store: MvpDataStore,
):
    snapshot = demo_store.get_snapshot()
    dates = demo_store.list_dates(metric_code="water_level")
    layer = demo_store.get_map_layers(MapLayersQuery(metric_code="water_level", observed_at=dates[0]))
    series = demo_store.get_plot_series(
        "demo-ricefield-2025-A01",
        PlotSeriesQuery(metric_code="water_level"),
    )

    assert len(dates) == 134
    assert {plot.region for plot in snapshot.plots} == {"试验一区", "试验二区"}
    assert len(snapshot.devices) == 9
    assert len(snapshot.growth_stages) >= 8 * 6
    assert snapshot.farm_events
    assert len(layer.layers[0].feature_collection["features"]) == 8
    assert series is not None
    assert len(series.series[0].points) == 134


def test_scenario_overview_returns_dashboard_ready_twin_state(
    client_with_demo_data: TestClient,
):
    response = client_with_demo_data.get("/api/scenarios/demo-ricefield-2025/overview")

    assert response.status_code == 200
    body = response.json()
    assert body["scenario"]["scenario_id"] == "demo-ricefield-2025"
    assert body["stat_cards"] == [
        {"label": "地块数量", "value": "8", "note": "程序生成示例地块（Mock）"},
        {"label": "指标数量", "value": "18", "note": "数字孪生指标字典"},
        {"label": "观测天数", "value": "134", "note": "2025-05-20 至 2025-09-30"},
        {"label": "预警数量", "value": "6", "note": "数据质量问题：缺失、突变与漂移"},
    ]
    assert 90 <= body["health_score"] <= 100
    assert body["default_metric_code"] == "water_level"
    assert body["default_observed_at"] == "2025-07-20"
    assert body["quality_counts"]["missing"] >= 4
    assert body["quality_counts"]["drift"] >= 1
    assert body["region_status"] == [
        {"region": "试验一区", "plot_count": 4, "warning_count": 4},
        {"region": "试验二区", "plot_count": 4, "warning_count": 2},
    ]


def test_map_layers_plot_summary_and_series_return_twin_metric_data(
    client_with_demo_data: TestClient,
):
    layer_response = client_with_demo_data.get(
        "/api/map/layers?metric_code=water_level&observed_at=2025-07-11"
    )
    summary_response = client_with_demo_data.get("/api/plots/demo-ricefield-2025-A01/summary")
    series_response = client_with_demo_data.get(
        "/api/plots/demo-ricefield-2025-A01/series?metric_code=water_level&start_date=2025-07-01&end_date=2025-07-31"
    )

    assert layer_response.status_code == 200
    features = layer_response.json()["layers"][0]["feature_collection"]["features"]
    by_code = {feature["properties"]["plot_code"]: feature["properties"] for feature in features}
    assert by_code["A01"]["metric_code"] == "water_level"
    assert by_code["A01"]["quality_flag"] == "normal"
    assert by_code["A03"]["quality_flag"] == "missing"
    assert by_code["A03"]["value"] is None
    assert "batch_id" in by_code["A01"]
    assert "source_file" not in by_code["A01"]

    assert summary_response.status_code == 200
    summary = summary_response.json()
    assert summary["plot"]["plot_id"] == "demo-ricefield-2025-A01"
    assert {item["metric_code"] for item in summary["latest_observations"]} >= {
        "water_level",
        "air_temperature",
        "crop_growth",
        "plant_height",
        "accumulated_temperature",
    }
    assert all("source_file" not in item for item in summary["latest_observations"])

    assert series_response.status_code == 200
    series = series_response.json()["series"][0]
    assert series["metric_code"] == "water_level"
    assert len(series["points"]) == 31
    assert "batch_id" in series["points"][0]


def test_metric_compare_defaults_to_playback_date_and_ranks_plots(client_with_demo_data: TestClient):
    response = client_with_demo_data.get("/api/analysis/metric-compare?metric_code=water_level")

    assert response.status_code == 200
    body = response.json()
    assert body["metric_code"] == "water_level"
    assert body["observed_at"] == "2025-07-20"
    assert body["total"] == 8
    assert body["items"][-1]["plot_code"] == "A02"  # 渗漏地块水位最低
    assert body["items"] == sorted(body["items"], key=lambda item: item["rank"])


def test_warnings_api_returns_grouped_quality_issues(client_with_demo_data: TestClient):
    response = client_with_demo_data.get("/api/analysis/warnings")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 6
    assert {item["warning_type"] for item in body["items"]} == {"missing", "outlier", "drift"}
    assert body["items"][0]["scenario_id"] == "demo-ricefield-2025"
    assert all(item["message"] for item in body["items"])
    assert all("source_file" not in item for item in body["items"])


def test_removed_import_and_export_routes_are_not_part_of_twin_mvp(
    client_with_demo_data: TestClient,
):
    assert client_with_demo_data.get("/api/imports").status_code == 404
    assert client_with_demo_data.get("/api/imports/not-found/report").status_code == 404
    assert client_with_demo_data.get("/api/export/report").status_code == 404


def test_missing_resources_return_readable_chinese_errors(
    client_with_demo_data: TestClient,
):
    plot_response = client_with_demo_data.get("/api/plots/not-found/summary")
    warning_response = client_with_demo_data.get("/api/analysis/warnings?scenario_id=not-found")
    metric_response = client_with_demo_data.get("/api/map/layers?metric_code=maturity_prediction")

    assert plot_response.status_code == 404
    assert plot_response.json()["detail"] == "未找到地块：not-found"
    assert warning_response.status_code == 404
    assert warning_response.json()["detail"] == "未找到场景：not-found"
    assert metric_response.status_code == 404
    assert metric_response.json()["detail"] == "未找到指标：maturity_prediction"
