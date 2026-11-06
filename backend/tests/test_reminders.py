"""WP2 智能提醒规则引擎：命中与不命中、可追溯、边界文案、回放口径。"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta

import pytest

from app.schemas.data_model import MetricObservation
from app.services.mock import build_mock_bundle, config
from app.services.reminder_rules import FIELD_CONFIRM, RULES, RULES_BY_CODE
from app.services.reminders import _Context, _water_reminders, build_default_reminders, reminders_active_on


@pytest.fixture(scope="module")
def reminders():
    return list(build_default_reminders())


@pytest.fixture(scope="module")
def by_rule(reminders):
    table: dict[str, list] = {}
    for item in reminders:
        table.setdefault(item.rule_code, []).append(item)
    return table


def _synthetic(plot_code: str, start: datetime, values: list[float]) -> list[MetricObservation]:
    return [
        MetricObservation.model_construct(
            id=f"synthetic-{plot_code}-{index}",
            plot_id=config.plot_id(plot_code),
            plot_code=plot_code,
            device_id=config.field_node_id(plot_code),
            metric_code="water_level",
            value=value,
            unit="cm",
            observed_at=start + timedelta(hours=index),
            batch_id="batch-synthetic",
            data_source_id=config.SOURCE_FIELD_NODE,
            quality_flag="normal",
        )
        for index, value in enumerate(values)
    ]


def _water_rules_for(values: list[float], start: datetime) -> list:
    ctx = _Context(build_mock_bundle())
    ctx.water_level = {"A01": _synthetic("A01", start, values)}
    return _water_reminders(ctx)


# ---------- 规则定义 ----------

def test_rule_catalogue_covers_five_categories():
    assert {rule.category for rule in RULES} == {"water", "environment", "growth_stage", "device", "data_quality"}
    assert set(RULES_BY_CODE) == {
        "W01", "W02", "W03", "W04", "E01", "E02", "E03", "G01", "G02", "D01", "D02", "Q01", "Q02", "Q03",
    }


# ---------- 水分规则：合成数据命中 / 不命中 ----------

TILLERING = datetime(2025, 6, 10, 0, 0, tzinfo=config.TZ)
GRAIN_FILLING = datetime(2025, 8, 25, 0, 0, tzinfo=config.TZ)
JOINTING = datetime(2025, 7, 8, 0, 0, tzinfo=config.TZ)


def test_w01_hits_after_six_hours_below_lower_bound():
    result = _water_rules_for([3, 3] + [0.5] * 7 + [3], TILLERING)
    w01 = [item for item in result if item.rule_code == "W01"]
    assert len(w01) == 1
    assert w01[0].level == "attention"
    assert w01[0].triggered_at == TILLERING + timedelta(hours=7)
    assert w01[0].resolved_at == TILLERING + timedelta(hours=9)


def test_w01_ignores_short_dips_and_escalates_in_sensitive_stage():
    assert not [item for item in _water_rules_for([3] + [0.5] * 5 + [3], TILLERING) if item.rule_code == "W01"]
    long_dip = [item for item in _water_rules_for([0.5] * 25, JOINTING) if item.rule_code == "W01"]
    assert long_dip[0].level == "critical"
    short_dip = [item for item in _water_rules_for([0.5] * 8, JOINTING) if item.rule_code == "W01"]
    assert short_dip[0].level == "warning"


def test_w02_hits_only_when_awd_threshold_persists():
    assert [item.rule_code for item in _water_rules_for([-16] * 6, GRAIN_FILLING)] == ["W02"]
    assert not _water_rules_for([-16] * 5, GRAIN_FILLING)
    assert not _water_rules_for([-10] * 12, GRAIN_FILLING)


def test_w03_hits_when_drying_window_stays_wet():
    drying = datetime(2025, 6, 29, 0, 0, tzinfo=config.TZ)
    assert [item.rule_code for item in _water_rules_for([2] * 24, drying)] == ["W03"]
    assert not _water_rules_for([2] * 23, drying)


def test_w04_hits_on_prolonged_flooding_but_not_during_deep_water_protection():
    assert [item.rule_code for item in _water_rules_for([12] * 12, TILLERING)] == ["W04"]
    assert not _water_rules_for([12] * 11, TILLERING)
    deep_water = datetime(2025, 7, 19, 0, 0, tzinfo=config.TZ)
    assert not _water_rules_for([15] * 24, deep_water)


def test_outlier_readings_do_not_trigger_water_rules():
    readings = _synthetic("A01", TILLERING, [45.0] * 13)
    for record in readings:
        record.quality_flag = "outlier"
    ctx = _Context(build_mock_bundle())
    ctx.water_level = {"A01": readings}
    assert not _water_reminders(ctx)


# ---------- Mock 场景中的命中 ----------

def test_mock_scenario_hits_expected_personas(by_rule):
    assert {item.plot_code for item in by_rule["W01"]} <= {"A02", "B02"}
    assert sum(1 for item in by_rule["W01"] if item.plot_code == "A02") >= 5
    assert all(item.level in {"warning", "critical"} for item in by_rule["W01"] if item.stage_code in {"jointing_booting", "heading_flowering"})
    assert [item.plot_code for item in by_rule["W03"]] == ["B02"]
    assert [item.plot_code for item in by_rule["W04"]] == ["B02"]
    assert [item.plot_code for item in by_rule["D01"]] == ["A03"]
    assert by_rule["D01"][0].level == "warning"
    assert [item.plot_code for item in by_rule["Q01"]] == ["A03"]  # 4 个指标合并为 1 条
    assert [item.plot_code for item in by_rule["Q02"]] == ["B01"]
    assert [item.plot_code for item in by_rule["Q03"]] == ["B04"]
    assert [item.plot_code for item in by_rule["G02"]] == ["B03"]
    assert by_rule["G02"][0].resolved_at is None


def test_control_plot_only_receives_growth_stage_tips(reminders):
    for item in reminders:
        if item.plot_code == "A01":
            assert item.category == "growth_stage"
        if config.plot_id("A01") in item.affected_plot_ids and item.category not in {"growth_stage", "environment"}:
            pytest.fail(item.reminder_id)


def test_cold_spell_reminder_is_scenario_level_and_names_unprotected_plot(by_rule):
    cold = by_rule["E01"]
    assert len(cold) == 1
    assert cold[0].plot_id is None
    assert len(cold[0].affected_plot_ids) == 8
    assert "A02 未记录深水护胎" in cold[0].message
    assert cold[0].triggered_at.date().isoformat() == "2025-07-18"
    assert "E02" not in by_rule and "E03" not in by_rule


def test_growth_tips_are_grouped_by_stage_and_day(by_rule):
    tips = by_rule["G01"]
    assert len(tips) == 14
    assert all(item.level == "info" for item in tips)
    assert all(item.resolved_at - item.triggered_at == timedelta(hours=24) for item in tips)


# ---------- 可追溯与边界 ----------

def test_every_reminder_is_traceable_and_bounded(reminders):
    bundle = build_mock_bundle()
    observation_ids = {record.id for record in bundle.observations}
    issue_ids = {issue.issue_id for issue in bundle.quality_issues}
    for item in reminders:
        assert item.rule_code in RULES_BY_CODE
        assert item.threshold
        assert item.suggestion.endswith(FIELD_CONFIRM)
        for banned in ("施肥量", "用药", "喷施", "自动开闸", "确诊"):
            assert banned not in item.suggestion + item.message
        assert set(item.evidence.observation_ids) <= observation_ids, item.reminder_id
        if item.evidence.issue_id:
            assert item.evidence.issue_id in issue_ids
        if item.category == "water":
            assert item.evidence.observation_ids
            assert item.stage_code


def test_reminder_ids_are_unique(reminders):
    ids = [item.reminder_id for item in reminders]
    assert len(ids) == len(set(ids))


def test_season_volume_and_default_date_playback(reminders):
    assert 20 <= len(reminders) <= 40
    active = reminders_active_on(reminders, config.DEFAULT_DATE)
    assert 3 <= len(active) <= 6
    assert {"water", "environment", "growth_stage"} <= set(Counter(item.category for item in active))
