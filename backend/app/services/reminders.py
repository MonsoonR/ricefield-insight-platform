"""智能提醒规则引擎：把观测、生育期、农事记录和设备状态转换为可追溯的提醒。

只提醒、不控制；每条提醒带规则编码、阈值、生育期与证据，结尾提示需结合田间实际确认。
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable
from datetime import date, datetime, time, timedelta
from functools import lru_cache

from app.core.metric_dictionary import WATER_LEVEL_STAGE_RANGES
from app.schemas.data_model import MetricObservation, Reminder, ReminderEvidence
from app.services.mock import config
from app.services.mock.bundle import MockDataBundle, build_mock_bundle
from app.services.reminder_rules import FIELD_CONFIRM, SENSITIVE_STAGES, THRESHOLDS

HOUR = timedelta(hours=1)
BASELINE_PLOT = "A01"
DEEP_WATER_MAX_CM = 20.0
DEEP_WATER_RETREAT = timedelta(hours=24)  # 深水护胎结束后的退水期


@lru_cache(maxsize=1)
def build_default_reminders() -> tuple[Reminder, ...]:
    return tuple(build_reminders(build_mock_bundle()))


@lru_cache(maxsize=1)
def default_context() -> "_Context":
    return _Context(build_mock_bundle())


def water_target_band(plot_code: str, day: date) -> tuple[str, float, float]:
    """规则引擎使用的田面水位目标区间（当日正午口径）：(目标编码, 下限, 上限)。"""
    target, _, low, high = default_context().band(plot_code, datetime.combine(day, time(12, 0), tzinfo=config.TZ))
    return target, low, high


def reminders_active_on(reminders: Iterable[Reminder], day: date) -> list[Reminder]:
    """该日任一时刻处于未解除状态的提醒（用于历史回放）。"""
    start = datetime.combine(day, time(0, 0), tzinfo=config.TZ)
    end = start + timedelta(days=1)
    return [
        item for item in reminders
        if item.triggered_at < end and (item.resolved_at is None or item.resolved_at > start)
    ]


def build_reminders(bundle: MockDataBundle) -> list[Reminder]:
    context = _Context(bundle)
    reminders: list[Reminder] = []
    reminders += _water_reminders(context)
    reminders += _environment_reminders(context)
    reminders += _growth_reminders(context)
    reminders += _device_reminders(context)
    reminders += _quality_reminders(context)
    reminders.sort(key=lambda item: (item.triggered_at, item.rule_code, item.plot_code or ""))
    return reminders


class _Context:
    def __init__(self, bundle: MockDataBundle) -> None:
        self.bundle = bundle
        self.stages: dict[str, list] = defaultdict(list)
        for record in bundle.growth_stages:
            self.stages[record.plot_code].append(record)
        for records in self.stages.values():
            records.sort(key=lambda item: item.start_date)
        self.drying: dict[str, tuple[date, date]] = {}
        self.final_start: dict[str, date] = {}
        self.deep_water: dict[str, list[tuple[datetime, datetime]]] = defaultdict(list)
        for event in bundle.farm_events:
            if event.plot_code is None:
                continue
            if event.event_type == "mid_season_drying" and event.ended_at:
                self.drying[event.plot_code] = (event.started_at.date(), event.ended_at.date())
            elif event.event_type == "final_drainage":
                self.final_start[event.plot_code] = event.started_at.date()
            elif event.event_type == "deep_water_protection":
                end = event.ended_at or event.started_at + timedelta(days=5)
                self.deep_water[event.plot_code].append((event.started_at, end))
        self.water_level: dict[str, list[MetricObservation]] = defaultdict(list)
        for record in bundle.observations:
            if record.metric_code == "water_level" and record.plot_code:
                self.water_level[record.plot_code].append(record)

    def stage_on(self, plot_code: str, day: date) -> str:
        current = "pre_transplant"
        for record in self.stages[plot_code]:
            if record.start_date <= day:
                current = record.stage_code
        return current

    def stage_start(self, plot_code: str, stage_code: str) -> date | None:
        return next((r.start_date for r in self.stages[plot_code] if r.stage_code == stage_code), None)

    def band(self, plot_code: str, moment: datetime) -> tuple[str, str, float, float]:
        """返回 (目标编码, 生育期编码, 下限, 上限)。目标来自指标字典 + 农事计划。"""
        day = moment.date()
        stage = self.stage_on(plot_code, day)
        final = self.final_start.get(plot_code)
        if final and day >= final:
            rng = WATER_LEVEL_STAGE_RANGES["maturity"]
            return "maturity", stage, rng.min, rng.max
        drying = self.drying.get(plot_code)
        if drying and drying[0] <= day <= drying[1]:
            rng = WATER_LEVEL_STAGE_RANGES["mid_season_drying"]
            return "mid_season_drying", stage, rng.min, rng.max
        rng = WATER_LEVEL_STAGE_RANGES[stage]
        high = rng.max
        for start, end in self.deep_water[plot_code]:
            if start <= moment <= end:
                high = DEEP_WATER_MAX_CM
                break
            # 退水期：护胎结束后上限在 DEEP_WATER_RETREAT 内线性降回阶段上限，排水需要时间，不应一结束就判偏高。
            if end < moment <= end + DEEP_WATER_RETREAT:
                remaining = 1 - (moment - end) / DEEP_WATER_RETREAT
                high = max(high, round(rng.max + (DEEP_WATER_MAX_CM - rng.max) * remaining, 1))
        return stage, stage, rng.min, high


def _runs(items: list, predicate: Callable[[object], bool]) -> list[list]:
    runs: list[list] = []
    current: list = []
    for item in items:
        if predicate(item):
            current.append(item)
        elif current:
            runs.append(current)
            current = []
    if current:
        runs.append(current)
    return runs


def _valid(record: MetricObservation) -> bool:
    return record.value is not None and record.quality_flag not in {"outlier", "error"}


def _evidence(records: list[MetricObservation]) -> ReminderEvidence:
    ids = [record.id for record in records]
    if len(ids) > 48:
        ids = ids[:24] + ids[-24:]
    return ReminderEvidence(
        observation_ids=ids,
        batch_id=records[0].batch_id,
        data_source_id=records[0].data_source_id,
    )


def _stage_name(code: str) -> str:
    return config.STAGE_NAMES.get(code, code)


# ---------- 水分 ----------

def _water_reminders(ctx: _Context) -> list[Reminder]:
    result: list[Reminder] = []
    w01, w02, w03, w04 = THRESHOLDS["W01"], THRESHOLDS["W02"], THRESHOLDS["W03"], THRESHOLDS["W04"]
    for plot_code, readings in ctx.water_level.items():
        plot_id = config.plot_id(plot_code)
        device_id = config.field_node_id(plot_code)
        bands = {record.observed_at: ctx.band(plot_code, record.observed_at) for record in readings}

        def below_low(record) -> bool:
            target, stage, low, _ = bands[record.observed_at]
            return _valid(record) and target in {"recovering", "tillering", *SENSITIVE_STAGES} and record.value < low

        for run in _runs(readings, below_low):
            if len(run) < w01["min_hours"]:
                continue
            target, stage, low, _ = bands[run[0].observed_at]
            sensitive = stage in SENSITIVE_STAGES
            level = "critical" if len(run) >= w01["critical_hours"] else ("warning" if sensitive else "attention")
            lowest = min(record.value for record in run)
            result.append(_reminder(
                "W01", "water", level, plot_code=plot_code, device_id=device_id, stage_code=stage,
                metric_code="water_level",
                triggered_at=run[int(w01["min_hours"]) - 1].observed_at,
                resolved_at=run[-1].observed_at + HOUR,
                observed_value=lowest,
                threshold=f"≥ {low:g} cm（{_stage_name(stage)}下限）",
                title=f"{plot_code} 水位低于{_stage_name(stage)}下限",
                message=f"{plot_code} 田面水位自 {_hm(run[0].observed_at)} 起低于 {low:g} cm，共 {len(run)} 小时，最低 {lowest:g} cm。",
                suggestion="检查进水口与田埂渗漏，适时复水。",
                evidence=_evidence(run),
            ))

        def awd_low(record) -> bool:
            target, *_ = bands[record.observed_at]
            return _valid(record) and target == "grain_filling" and record.value <= w02["level_cm"]

        for run in _runs(readings, awd_low):
            if len(run) < w02["min_hours"]:
                continue
            lowest = min(record.value for record in run)
            result.append(_reminder(
                "W02", "water", "attention", plot_code=plot_code, device_id=device_id, stage_code="grain_filling",
                metric_code="water_level",
                triggered_at=run[int(w02["min_hours"]) - 1].observed_at,
                resolved_at=run[-1].observed_at + HOUR,
                observed_value=lowest,
                threshold=f"> {w02['level_cm']:g} cm（干湿交替复水参考）",
                title=f"{plot_code} 已到干湿交替复水阈值",
                message=f"{plot_code} 灌浆结实期水位自 {_hm(run[0].observed_at)} 起不高于 {w02['level_cm']:g} cm，共 {len(run)} 小时，最低 {lowest:g} cm。",
                suggestion="可复水至 3–5 cm。",
                evidence=_evidence(run),
            ))

        def wet_when_dry(record) -> bool:
            target, *_ = bands[record.observed_at]
            return _valid(record) and target in {"mid_season_drying", "maturity"} and record.value > w03["level_cm"]

        for run in _runs(readings, wet_when_dry):
            if len(run) < w03["min_hours"]:
                continue
            target, stage, *_ = bands[run[0].observed_at]
            phase = "晒田" if target == "mid_season_drying" else "断水落干"
            highest = max(record.value for record in run)
            result.append(_reminder(
                "W03", "water", "attention", plot_code=plot_code, device_id=device_id, stage_code=stage,
                metric_code="water_level",
                triggered_at=run[int(w03["min_hours"]) - 1].observed_at,
                resolved_at=run[-1].observed_at + HOUR,
                observed_value=highest,
                threshold=f"≤ {w03['level_cm']:g} cm（{phase}期间）",
                title=f"{plot_code} {phase}期间仍有积水",
                message=f"{plot_code} 在{phase}期间自 {_hm(run[0].observed_at)} 起水位高于 {w03['level_cm']:g} cm，共 {len(run)} 小时，最高 {highest:g} cm。",
                suggestion="检查排水沟是否通畅。",
                evidence=_evidence(run),
            ))

        def too_high(record) -> bool:
            _, _, _, high = bands[record.observed_at]
            return _valid(record) and record.value > high + w04["margin_cm"]

        for run in _runs(readings, too_high):
            if len(run) < w04["min_hours"]:
                continue
            target, stage, _, high = bands[run[0].observed_at]
            highest = max(record.value for record in run)
            result.append(_reminder(
                "W04", "water", "attention", plot_code=plot_code, device_id=device_id, stage_code=stage,
                metric_code="water_level",
                triggered_at=run[int(w04["min_hours"]) - 1].observed_at,
                resolved_at=run[-1].observed_at + HOUR,
                observed_value=highest,
                threshold=f"≤ {high + w04['margin_cm']:g} cm（目标上限 {high:g} cm + {w04['margin_cm']:g} cm）",
                title=f"{plot_code} 水位超过目标上限",
                message=f"{plot_code} 田面水位自 {_hm(run[0].observed_at)} 起超过目标上限 {w04['margin_cm']:g} cm 以上，共 {len(run)} 小时，最高 {highest:g} cm。",
                suggestion="排出多余水层，检查排水口。",
                evidence=_evidence(run),
            ))
    return result


def _hm(moment: datetime) -> str:
    """提醒文案里的时刻：MM-DD HH:MM。"""
    return moment.strftime("%m-%d %H:%M")


def _reminder(rule_code: str, category: str, level: str, *, triggered_at: datetime, suggestion: str, **fields) -> Reminder:
    plot_code = fields.pop("plot_code", None)
    affected = fields.pop("affected_plot_ids", None)
    plot_id = config.plot_id(plot_code) if plot_code else None
    key = plot_code or "scenario"
    return Reminder(
        reminder_id=f"rem-{key}-{rule_code}-{triggered_at.strftime('%Y%m%dT%H%M')}",
        scenario_id=config.SCENARIO_ID,
        rule_code=rule_code,
        category=category,
        level=level,
        plot_id=plot_id,
        plot_code=plot_code,
        affected_plot_ids=affected if affected is not None else ([plot_id] if plot_id else []),
        triggered_at=triggered_at,
        suggestion=f"{suggestion}{FIELD_CONFIRM}",
        **fields,
    )


def _station_evidence(metric_code: str, moments: list[datetime]) -> ReminderEvidence:
    ids = [f"{config.WEATHER_STATION_ID}-{metric_code}-{moment.strftime('%Y%m%d%H')}" for moment in moments]
    if len(ids) > 48:
        ids = ids[:24] + ids[-24:]
    return ReminderEvidence(
        observation_ids=ids,
        batch_id=f"{config.BATCH_PREFIX[config.SOURCE_WEATHER]}-{moments[0].strftime('%Y%m%d')}",
        data_source_id=config.SOURCE_WEATHER,
    )


def _plots_in_stage(ctx: _Context, day: date, stages: set[str]) -> list[str]:
    return [persona.code for persona in config.PERSONAS if ctx.stage_on(persona.code, day) in stages]


# ---------- 环境 ----------

def _environment_reminders(ctx: _Context) -> list[Reminder]:
    weather = ctx.bundle.weather
    result: list[Reminder] = []

    limit = THRESHOLDS["E01"]["daily_mean_c"]
    flags: list[tuple[datetime, float, list[str]] | None] = []
    for index, moment in enumerate(weather.hours):
        if index < 23:
            flags.append(None)
            continue
        mean = sum(weather.air_temperature[index - 23:index + 1]) / 24
        plots = _plots_in_stage(ctx, moment.date(), {"jointing_booting"})
        flags.append((moment, mean, plots) if mean < limit and plots else None)
    for run in _runs(flags, lambda item: item is not None):
        start, end = run[0][0], run[-1][0]
        affected = sorted({code for _, _, plots in run for code in plots})
        lowest = min(mean for _, mean, _ in run)
        unprotected = [
            code for code in affected
            if not any(s <= end and e >= start for s, e in ctx.deep_water[code])
        ]
        note = f"其中 {'、'.join(unprotected)} 未记录深水护胎。" if unprotected else ""
        result.append(_reminder(
            "E01", "environment", "warning",
            affected_plot_ids=[config.plot_id(code) for code in affected],
            device_id=config.WEATHER_STATION_ID, stage_code="jointing_booting", metric_code="air_temperature",
            triggered_at=start, resolved_at=end + HOUR, observed_value=round(lowest, 1),
            threshold=f"≥ {limit:g} °C（过去 24 小时均温）",
            title="孕穗期低温冷害风险",
            message=f"过去 24 小时均温降至 {lowest:.1f} °C，{'、'.join(affected)} 处于拔节孕穗期。{note}",
            suggestion="可考虑灌深水护胎（10–15 cm）并加强观察。",
            evidence=_station_evidence("air_temperature", [item[0] for item in run]),
        ))

    hot_limit = THRESHOLDS["E02"]["daily_max_c"]
    days = config.season_days()
    hot_flags = []
    for index, day in enumerate(days):
        block = weather.air_temperature[index * 24:(index + 1) * 24]
        plots = _plots_in_stage(ctx, day, {"heading_flowering"})
        hot_flags.append((day, max(block), plots) if max(block) >= hot_limit and plots else None)
    for run in _runs(hot_flags, lambda item: item is not None):
        affected = sorted({code for _, _, plots in run for code in plots})
        highest = max(value for _, value, _ in run)
        start = datetime.combine(run[0][0], time(12, 0), tzinfo=config.TZ)
        result.append(_reminder(
            "E02", "environment", "warning",
            affected_plot_ids=[config.plot_id(code) for code in affected],
            device_id=config.WEATHER_STATION_ID, stage_code="heading_flowering", metric_code="air_temperature",
            triggered_at=start, resolved_at=datetime.combine(run[-1][0] + timedelta(days=1), time(0, 0), tzinfo=config.TZ),
            observed_value=round(highest, 1), threshold=f"< {hot_limit:g} °C（日最高气温）",
            title="抽穗扬花期高温风险",
            message=f"日最高气温达 {highest:.1f} °C，{'、'.join(affected)} 处于抽穗扬花期。",
            suggestion="注意保持水层。",
            evidence=_station_evidence("air_temperature", [start]),
        ))

    humid = THRESHOLDS["E03"]
    window = timedelta(days=humid["window_days"])
    heading_starts = {persona.code: ctx.stage_start(persona.code, "heading_flowering") for persona in config.PERSONAS}
    humid_flags = []
    for moment, value in zip(weather.hours, weather.air_humidity):
        plots = [
            code for code, start in heading_starts.items()
            if start and abs(moment.date() - start) <= window
        ]
        humid_flags.append((moment, value, plots) if value >= humid["humidity_pct"] and plots else None)
    for run in _runs(humid_flags, lambda item: item is not None):
        if len(run) < humid["min_hours"]:
            continue
        affected = sorted({code for _, _, plots in run for code in plots})
        result.append(_reminder(
            "E03", "environment", "attention",
            affected_plot_ids=[config.plot_id(code) for code in affected],
            device_id=config.WEATHER_STATION_ID, metric_code="air_humidity",
            triggered_at=run[int(humid["min_hours"]) - 1][0], resolved_at=run[-1][0] + HOUR,
            observed_value=min(value for _, value, _ in run),
            threshold=f"< {humid['humidity_pct']:g}%（连续 {humid['min_hours']:g} 小时）",
            title="抽穗前后持续高湿",
            message=f"空气湿度 ≥ {humid['humidity_pct']:g}% 已持续 {len(run)} 小时，{'、'.join(affected)} 处于抽穗前后。",
            suggestion="病害发生条件变好，建议加强巡查（不作诊断）。",
            evidence=_station_evidence("air_humidity", [item[0] for item in run]),
        ))
    return result


# ---------- 生育期 ----------

def _growth_reminders(ctx: _Context) -> list[Reminder]:
    result: list[Reminder] = []
    thresholds = ctx.bundle.stage_thresholds
    display = timedelta(hours=THRESHOLDS["G01"]["display_hours"])
    groups: dict[tuple[str, date], list[str]] = defaultdict(list)
    for record in ctx.bundle.growth_stages:
        if record.stage_code != "recovering":
            groups[(record.stage_code, record.start_date)].append(record.plot_code)
    for (stage_code, start), plots in sorted(groups.items(), key=lambda item: (item[0][1], item[0][0])):
        plots.sort()
        moment = datetime.combine(start, time(8, 0), tzinfo=config.TZ)
        single = plots[0] if len(plots) == 1 else None
        result.append(_reminder(
            "G01", "growth_stage", "info",
            plot_code=single,
            affected_plot_ids=[config.plot_id(code) for code in plots],
            stage_code=stage_code, metric_code="accumulated_temperature",
            triggered_at=moment, resolved_at=moment + display,
            observed_value=round(thresholds[stage_code]),
            threshold=f"有效积温 ≥ {thresholds[stage_code]:.0f} °C·d",
            title=f"{'、'.join(plots)} 疑似进入{_stage_name(stage_code)}",
            message=f"{'、'.join(plots)} 有效积温达到{_stage_name(stage_code)}阈值 {thresholds[stage_code]:.0f} °C·d。",
            suggestion="建议到田间确认生育期。",
            evidence=ReminderEvidence(
                observation_ids=[f"{config.plot_id(code)}-accumulated_temperature-{start.strftime('%Y%m%d')}" for code in plots],
                data_source_id=config.SOURCE_DERIVED,
                batch_id=f"{config.BATCH_PREFIX[config.SOURCE_DERIVED]}-{start.strftime('%Y%m%d')}",
            ),
        ))

    lag_limit = timedelta(days=THRESHOLDS["G02"]["lag_days"])
    stage_codes = [code for code, _, _ in config.STAGES if code != "recovering"]
    for persona in config.PERSONAS:
        if persona.code == BASELINE_PLOT:
            continue
        for stage_code in stage_codes:
            own = ctx.stage_start(persona.code, stage_code)
            base = ctx.stage_start(BASELINE_PLOT, stage_code)
            if own is None or base is None or own - base < lag_limit:
                continue
            lag = (own - base).days
            result.append(_reminder(
                "G02", "growth_stage", "attention",
                plot_code=persona.code, stage_code=stage_code,
                triggered_at=datetime.combine(own, time(8, 0), tzinfo=config.TZ), resolved_at=None,
                observed_value=float(lag),
                threshold=f"< {lag_limit.days} 天（与对照田 {BASELINE_PLOT} 相比）",
                title=f"{persona.code} 生育进程落后对照田",
                message=f"{persona.code} 进入{_stage_name(stage_code)}比对照田 {BASELINE_PLOT} 晚 {lag} 天，生育进程持续落后。",
                suggestion="关注该地块的水分管理与长势，必要时复查插秧日期与苗情。",
                evidence=ReminderEvidence(data_source_id=config.SOURCE_DERIVED),
            ))
            break
    return result


# ---------- 设备 ----------

def _device_reminders(ctx: _Context) -> list[Reminder]:
    from app.services.mock.sensors import device_battery

    result: list[Reminder] = []
    offline_after = timedelta(hours=THRESHOLDS["D01"]["offline_hours"])
    warning_after = timedelta(hours=THRESHOLDS["D01"]["warning_hours"])
    for persona in config.PERSONAS:
        device_id = config.field_node_id(persona.code)
        seen = ctx.bundle.device_last_seen[device_id]
        for previous, following in zip(seen, seen[1:]):
            gap = following - previous
            if gap <= offline_after:
                continue
            triggered = previous + offline_after + HOUR
            if triggered >= following:
                continue
            silent_hours = int(gap / HOUR) - 1
            result.append(_reminder(
                "D01", "device", "warning" if gap - HOUR >= warning_after else "attention",
                plot_code=persona.code, device_id=device_id,
                triggered_at=triggered, resolved_at=following,
                observed_value=float(silent_hours),
                threshold=f"≤ {offline_after.seconds // 3600} 小时无上报",
                title=f"FN-{persona.code} 田间节点离线",
                message=f"FN-{persona.code} 自 {previous.strftime('%m-%d %H:%M')} 起无上报，共 {silent_hours} 小时，于 {following.strftime('%m-%d %H:%M')} 恢复。",
                suggestion="检查节点供电与通信。",
                evidence=ReminderEvidence(data_source_id=config.SOURCE_FIELD_NODE),
            ))
        battery_limit = THRESHOLDS["D02"]["battery_pct"]
        for day in config.season_days():
            moment = datetime.combine(day, time(12, 0), tzinfo=config.TZ)
            battery = device_battery(persona.code, moment)
            if battery < battery_limit:
                result.append(_reminder(
                    "D02", "device", "info", plot_code=persona.code, device_id=device_id,
                    triggered_at=moment, resolved_at=None, observed_value=float(battery),
                    threshold=f"≥ {battery_limit:g}%", title=f"FN-{persona.code} 电量低",
                    message=f"FN-{persona.code} 电量降至 {battery}%。", suggestion="安排更换电池。",
                    evidence=ReminderEvidence(data_source_id=config.SOURCE_FIELD_NODE),
                ))
                break
    return result


# ---------- 数据质量 ----------

def _quality_reminders(ctx: _Context) -> list[Reminder]:
    from app.core.metric_dictionary import get_metric_by_code

    result: list[Reminder] = []
    missing: dict[tuple[str, datetime, datetime], list] = defaultdict(list)
    for issue in ctx.bundle.quality_issues:
        if issue.issue_type == "missing":
            missing[(issue.device_id, issue.started_at, issue.ended_at)].append(issue)
            continue
        metric = get_metric_by_code(issue.metric_code)
        name = metric.metric_name if metric else issue.metric_code
        evidence = ReminderEvidence(
            issue_id=issue.issue_id, batch_id=issue.batch_id, data_source_id=issue.data_source_id,
            observation_ids=[f"{issue.plot_id}-{issue.metric_code}-{issue.started_at.strftime('%Y%m%d%H')}"],
        )
        if issue.issue_type == "drift":
            detect_after = timedelta(days=THRESHOLDS["Q03"]["days"])
            result.append(_reminder(
                "Q03", "data_quality", "attention", plot_code=issue.plot_code, device_id=issue.device_id,
                metric_code=issue.metric_code,
                triggered_at=min(issue.started_at + detect_after, issue.ended_at),
                resolved_at=issue.ended_at + HOUR, observed_value=issue.value,
                threshold=f"与相邻节点偏差连续 {detect_after.days} 天不扩大",
                title=f"{issue.plot_code} {name}疑似漂移", message=issue.message,
                suggestion="与相邻节点读数对比，必要时校准或更换探头。", evidence=evidence,
            ))
        else:
            result.append(_reminder(
                "Q02", "data_quality", "warning", plot_code=issue.plot_code, device_id=issue.device_id,
                metric_code=issue.metric_code, triggered_at=issue.started_at,
                resolved_at=issue.ended_at + HOUR, observed_value=issue.value,
                threshold=f"1 小时变化 ≤ {THRESHOLDS['Q02']['jump_cm_per_hour']:g} cm",
                title=f"{issue.plot_code} {name}读数突变", message=issue.message,
                suggestion="核对前后读数，确认是否为传感器毛刺；该读数已不计入日均值。", evidence=evidence,
            ))
    for (device_id, started, ended), issues in missing.items():
        first = issues[0]
        names = "、".join(
            (get_metric_by_code(item.metric_code).metric_name if get_metric_by_code(item.metric_code) else item.metric_code)
            for item in sorted(issues, key=lambda item: item.metric_code)
        )
        hours = int((ended - started) / HOUR) + 1
        result.append(_reminder(
            "Q01", "data_quality", "attention", plot_code=first.plot_code, device_id=device_id,
            triggered_at=started, resolved_at=ended + HOUR, observed_value=float(hours),
            threshold="按小时上报，不应缺失",
            title=f"{first.plot_code} 读数缺失 {hours} 小时",
            message=f"{first.plot_code} 田间节点在 {started.strftime('%m-%d %H:%M')} 至 {ended.strftime('%m-%d %H:%M')} 缺失 {names} 读数。",
            suggestion="确认缺失时段是否需要补录，缺失值不参与日均计算。",
            evidence=ReminderEvidence(issue_id=first.issue_id, batch_id=first.batch_id, data_source_id=first.data_source_id),
        ))
    return result
