"""情景推演（WP14）：水量平衡闭合、节水方向、敏感性、接口结构。"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.services import irrigation_scenarios as scenarios
from app.services.mock import config

client = TestClient(app)
URL = "/api/analysis/irrigation-scenarios"


def test_water_balance_closes_for_every_plot_and_strategy() -> None:
    for threshold in scenarios.THRESHOLD_OPTIONS:
        for code, item in scenarios.run_scenarios(threshold).items():
            for strategy, run in item.runs.items():
                inflow = run.irrigation_cm + run.rainfall_cm
                outflow = run.et_cm + run.percolation_cm + run.drainage_cm + run.storage_change_cm
                assert abs(inflow - outflow) < 1e-6, (threshold, code, strategy)
                assert len(run.levels) == len(config.season_hours())
                assert min(run.levels) >= scenarios.LEVEL_FLOOR_CM
                assert max(run.levels) <= scenarios.LEVEL_CEILING_CM


def test_flooding_keeps_water_and_awd_saves_irrigation() -> None:
    result = scenarios.run_scenarios(15)
    for code, item in result.items():
        flooding = item.runs[scenarios.FLOODING]
        awd = item.runs[scenarios.AWD]
        assert awd.irrigation_cm < flooding.irrigation_cm, code
        assert awd.percolation_cm < flooding.percolation_cm, code  # 少淹水、少渗漏是节水的主要来源
        assert awd.no_standing_water_hours > flooding.no_standing_water_hours, code
        assert flooding.root_stress_hours == 0, code


def test_deeper_drying_saves_more_but_adds_root_stress() -> None:
    saving = {}
    stress = {}
    for threshold in scenarios.THRESHOLD_OPTIONS:
        body = client.get(URL, params={"awd_threshold_cm": threshold}).json()
        saving[threshold] = body["saving"]["irrigation_percent"]
        stress[threshold] = body["field"][1]["root_stress_hours"]
    assert saving[10] < saving[15] < saving[20]
    assert saving[15] > 15
    assert stress[10] == 0 and stress[15] == 0
    assert stress[20] > 0


def test_awd_phases_follow_growth_stages() -> None:
    phases = scenarios.run_scenarios(15)["A01"].phases[scenarios.AWD]
    codes = [code for code, *_ in phases]
    assert codes[0] == "shallow" and codes[-1] == "final_drainage"
    assert {"awd", "mid_season_drying", "deep_water"} <= set(codes)
    deep = next(item for item in phases if item[0] == "deep_water")
    assert (deep[2].isoformat(), deep[3].isoformat()) == ("2025-07-18", "2025-07-21")
    flooding_codes = {code for code, *_ in scenarios.run_scenarios(15)["A01"].phases[scenarios.FLOODING]}
    assert "mid_season_drying" not in flooding_codes and "awd" not in flooding_codes


def test_endpoint_shape_and_defaults() -> None:
    response = client.get(URL)
    assert response.status_code == 200
    body = response.json()
    assert body["awd_threshold_cm"] == 15
    assert body["threshold_options"] == [10, 15, 20]
    assert [item["code"] for item in body["strategies"]] == ["continuous_flooding", "awd"]
    assert [item["strategy_code"] for item in body["field"]] == ["continuous_flooding", "awd"]
    assert len(body["plots"]) == 8
    assert body["series"]["plot_code"] == "A01"
    assert body["series"]["start"].startswith("2025-05-20T00:00:00")
    assert len(body["series"]["levels"][0]["values"]) == len(config.season_hours())
    assert len(body["daily"]) == len(config.season_days())
    last = body["daily"][-1]["cumulative_irrigation_m3"]
    assert last["continuous_flooding"] == body["field"][0]["irrigation_m3"]
    assert last["awd"] == body["field"][1]["irrigation_m3"]
    total = sum(plot["results"][0]["irrigation_m3"] for plot in body["plots"])
    assert abs(total - body["field"][0]["irrigation_m3"]) < 1
    assert any("不估算产量" in item for item in body["assumptions"])


def test_endpoint_plot_and_validation() -> None:
    response = client.get(URL, params={"plot_id": config.plot_id("B02"), "awd_threshold_cm": 20})
    assert response.status_code == 200
    assert response.json()["series"]["plot_code"] == "B02"
    assert client.get(URL, params={"awd_threshold_cm": 12}).status_code == 422
    assert client.get(URL, params={"plot_id": "missing"}).status_code == 404
