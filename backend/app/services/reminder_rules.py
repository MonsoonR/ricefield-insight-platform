"""智能提醒规则定义与默认阈值（演示默认值，见 docs/IMPORT_GUIDE.md）。

阈值集中在这里，规则执行逻辑在 app.services.reminders。
"""

from __future__ import annotations

from app.schemas.data_model import ReminderRule

FIELD_CONFIRM = "需结合田间实际确认。"
SENSITIVE_STAGES = ("jointing_booting", "heading_flowering")

THRESHOLDS: dict[str, dict[str, float]] = {
    "W01": {"min_hours": 6, "critical_hours": 24},
    "W02": {"level_cm": -15, "min_hours": 6},
    "W03": {"level_cm": 1, "min_hours": 24},
    "W04": {"margin_cm": 5, "min_hours": 12},
    "E01": {"daily_mean_c": 17},
    "E02": {"daily_max_c": 35},
    "E03": {"humidity_pct": 90, "min_hours": 48, "window_days": 7},
    "G01": {"display_hours": 24},
    "G02": {"lag_days": 4},
    "D01": {"offline_hours": 2, "warning_hours": 24},
    "D02": {"battery_pct": 20},
    "Q02": {"jump_cm_per_hour": 20},
    "Q03": {"days": 3},
}

IRRI_AWD = "IRRI 干湿交替（AWD）以田面下 15 cm 为复水参考。"
COLD_REGION_PRACTICE = "寒地稻区浅湿干间歇灌溉、够苗晒田、孕穗遇低温深水护胎的常见做法。"

RULES: tuple[ReminderRule, ...] = (
    ReminderRule(
        rule_code="W01",
        category="water",
        name="水位低于阶段下限",
        applies_to_stages=["recovering", "tillering", "jointing_booting", "heading_flowering"],
        condition="田面水位低于当前生育期目标下限，持续 ≥ 6 小时；拔节孕穗、抽穗扬花期升为预警，持续 ≥ 24 小时升为严重。",
        thresholds=THRESHOLDS["W01"],
        default_level="attention",
        reference=COLD_REGION_PRACTICE,
    ),
    ReminderRule(
        rule_code="W02",
        category="water",
        name="干湿交替复水阈值",
        applies_to_stages=["grain_filling"],
        condition="灌浆结实期田面水位 ≤ −15 cm，持续 ≥ 6 小时。",
        thresholds=THRESHOLDS["W02"],
        default_level="attention",
        reference=IRRI_AWD,
    ),
    ReminderRule(
        rule_code="W03",
        category="water",
        name="晒田或落干期仍有积水",
        applies_to_stages=["mid_season_drying", "maturity"],
        condition="晒田窗口或断水落干后，田面水位 > 1 cm 持续 ≥ 24 小时。",
        thresholds=THRESHOLDS["W03"],
        default_level="attention",
        reference=COLD_REGION_PRACTICE,
    ),
    ReminderRule(
        rule_code="W04",
        category="water",
        name="水位超过阶段上限",
        condition="田面水位超过当前目标上限 5 cm 以上，持续 ≥ 12 小时（深水护胎期间上限为 20 cm，结束后 24 小时退水期内逐步降回）。",
        thresholds=THRESHOLDS["W04"],
        default_level="attention",
        reference=COLD_REGION_PRACTICE,
    ),
    ReminderRule(
        rule_code="E01",
        category="environment",
        name="孕穗期低温冷害风险",
        applies_to_stages=["jointing_booting"],
        condition="有地块处于拔节孕穗期时，日均气温 < 17 °C。",
        thresholds=THRESHOLDS["E01"],
        default_level="warning",
        reference="寒地粳稻孕穗期遇 17 °C 以下低温易发生障碍型冷害（默认阈值）。",
    ),
    ReminderRule(
        rule_code="E02",
        category="environment",
        name="抽穗扬花期高温风险",
        applies_to_stages=["heading_flowering"],
        condition="有地块处于抽穗扬花期时，日最高气温 ≥ 35 °C。",
        thresholds=THRESHOLDS["E02"],
        default_level="warning",
        reference="抽穗扬花期高温影响授粉结实（默认阈值）。",
    ),
    ReminderRule(
        rule_code="E03",
        category="environment",
        name="抽穗前后持续高湿",
        applies_to_stages=["jointing_booting", "heading_flowering"],
        condition="抽穗前后 7 天内，空气湿度 ≥ 90% 持续 ≥ 48 小时。",
        thresholds=THRESHOLDS["E03"],
        default_level="attention",
        reference="持续高湿有利于病害发生，只提示加强巡查，不作诊断。",
    ),
    ReminderRule(
        rule_code="G01",
        category="growth_stage",
        name="疑似进入下一生育期",
        condition="地块有效积温达到下一阶段阈值；同日进入同一阶段的地块合并为一条，提示保留 24 小时。",
        thresholds=THRESHOLDS["G01"],
        default_level="info",
        reference="有效积温（基准 10 °C）阈值取自对照田 A01 的本季日历。",
    ),
    ReminderRule(
        rule_code="G02",
        category="growth_stage",
        name="生育进程落后对照田",
        condition="地块进入某一阶段比对照田 A01 晚 ≥ 4 天；持续落后期间保持未解除。",
        thresholds=THRESHOLDS["G02"],
        default_level="attention",
        reference="以对照田为基准比较生育进程。",
    ),
    ReminderRule(
        rule_code="D01",
        category="device",
        name="设备离线",
        condition="设备超过 2 小时无上报；超过 24 小时升为预警。",
        thresholds=THRESHOLDS["D01"],
        default_level="attention",
        reference="田间节点按小时上报。",
    ),
    ReminderRule(
        rule_code="D02",
        category="device",
        name="设备电量低",
        condition="田间节点电量低于 20%。",
        thresholds=THRESHOLDS["D02"],
        default_level="info",
        reference="低于 20% 时安排更换电池。",
    ),
    ReminderRule(
        rule_code="Q01",
        category="data_quality",
        name="读数缺失",
        condition="设备在某时段没有读数；同一设备同一时段的多个指标合并为一条。",
        thresholds={},
        default_level="attention",
        reference="数据治理：不隐藏缺失值。",
    ),
    ReminderRule(
        rule_code="Q02",
        category="data_quality",
        name="读数突变",
        condition="超出物理范围，或与前后读数相比突变（水位 1 小时变化 > 20 cm）。",
        thresholds=THRESHOLDS["Q02"],
        default_level="warning",
        reference="突变读数不计入日均值。",
    ),
    ReminderRule(
        rule_code="Q03",
        category="data_quality",
        name="探头疑似漂移",
        condition="与同类相邻节点的偏差连续 3 天扩大。",
        thresholds=THRESHOLDS["Q03"],
        default_level="attention",
        reference="需与相邻节点比对后校准。",
    ),
)

RULES_BY_CODE = {rule.rule_code: rule for rule in RULES}
