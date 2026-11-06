"""简化水量平衡：水位(t+1) = 水位(t) + 降水 − 蒸散 − 渗漏 + 灌水 − 排水，并模拟管理者行为。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from app.core.metric_dictionary import WATER_LEVEL_STAGE_RANGES
from app.services.mock import config
from app.services.mock.growth import PlotGrowth
from app.services.mock.weather import WeatherSeries

BELOW_SURFACE_FACTOR = 2.2  # 田面以下时，同样水量引起的观测管水位变化更大（孔隙度近似）
IRRIGATION_RATE_CM_H = 2.0
DRAINAGE_RATE_CM_H = 1.5
DRAIN_MARGIN_CM = 2.0
SENSITIVE_STAGES = {"jointing_booting", "heading_flowering"}


@dataclass
class ManagementEvent:
    event_type: str
    event_name: str
    started_at: datetime
    ended_at: datetime | None
    description: str


@dataclass
class WaterResult:
    levels: list[float]
    targets: list[tuple[str, float, float]]  # (目标阶段编码, 下限, 上限)
    events: list[ManagementEvent] = field(default_factory=list)
    stress_hours: dict[date, int] = field(default_factory=dict)


def cold_protection_days(weather: WeatherSeries) -> set[date]:
    return {day for day, mean in weather.daily_mean_temperature.items() if mean < config.COLD_DAY_MEAN_THRESHOLD}


def water_target(growth: PlotGrowth, day: date, cold_days: set[date]) -> tuple[str, float, float, bool]:
    """返回 (目标编码, 下限, 上限, 是否允许灌水)。"""
    final_start = growth.final_drainage_start()
    if final_start is not None and day >= final_start:
        rng = WATER_LEVEL_STAGE_RANGES["maturity"]
        return "maturity", rng.min, rng.max, False
    window = growth.drying_window()
    if window is not None and window[0] <= day <= window[1]:
        rng = WATER_LEVEL_STAGE_RANGES["mid_season_drying"]
        return "mid_season_drying", rng.min, rng.max, True
    stage = growth.stage_on(day)
    if stage == "jointing_booting" and growth.persona.cold_protection and day in cold_days:
        high = growth.persona.deep_water_cm
        return "deep_water_protection", high - config.DEEP_WATER_BAND_CM, high, True
    rng = WATER_LEVEL_STAGE_RANGES[stage]
    return stage, rng.min, rng.max, True


def _daily_et(weather: WeatherSeries, day: date) -> float:
    mean = weather.daily_mean_temperature[day]
    et = min(0.6, max(0.15, 0.18 + 0.02 * (mean - 10)))
    if weather.daily_rainfall[day] > 0:
        et *= 0.5
    return et


def _apply_net(level: float, net: float) -> float:
    if level >= 0:
        new = level + net
        return new if new >= 0 else new * BELOW_SURFACE_FACTOR
    deficit = -level / BELOW_SURFACE_FACTOR
    if net >= deficit:
        return net - deficit
    return level + net * BELOW_SURFACE_FACTOR


def simulate_water(growth: PlotGrowth, weather: WeatherSeries) -> WaterResult:
    persona = growth.persona
    cold_days = cold_protection_days(weather)
    level = 4.0
    levels: list[float] = []
    targets: list[tuple[str, float, float]] = []
    events: list[ManagementEvent] = []
    stress: dict[date, int] = {}

    pending_irrigation: datetime | None = None
    irrigating_since: datetime | None = None
    pending_drain: datetime | None = None
    draining_since: datetime | None = None
    last_target_code: str | None = None

    for index, moment in enumerate(weather.hours):
        day = moment.date()
        code, low, high, can_irrigate = water_target(growth, day, cold_days)

        if code != last_target_code:
            if last_target_code == "deep_water_protection":
                for item in reversed(events):
                    if item.event_type == "deep_water_protection" and item.ended_at is None:
                        item.ended_at = moment
                        break
            if code == "deep_water_protection":
                events.append(ManagementEvent(
                    "deep_water_protection", "深水护胎", moment, None,
                    f"拔节孕穗期遇低温，灌深水至 {high:.0f} cm 护胎。",
                ))
            # 目标切换后重新评估待执行动作；晒田结束、进入新阶段时按计划立即复水
            pending_irrigation = None
            pending_drain = None
            if last_target_code is not None and can_irrigate and level < low and irrigating_since is None:
                irrigating_since = moment
            last_target_code = code

        rain_cm = weather.rainfall[index] / 10
        et_day = _daily_et(weather, day)
        weight = 0.85 / 12 if 6 <= moment.hour < 18 else 0.15 / 12
        et = et_day * weight
        percolation_per_day = persona.percolation_cm_per_day
        irrigation_delay = persona.irrigation_delay_h
        if persona.leak_period and persona.leak_period[0] <= day <= persona.leak_period[1]:
            percolation_per_day = persona.leak_percolation_cm_per_day
            irrigation_delay = persona.leak_irrigation_delay_h or irrigation_delay
        percolation = percolation_per_day / 24
        if level < 0:
            percolation *= 0.3
        level = _apply_net(level, rain_cm - et - percolation)

        # 灌水
        if irrigating_since is not None:
            level += IRRIGATION_RATE_CM_H
            if level >= high:
                level = high
                events.append(ManagementEvent(
                    "irrigation", "复水", irrigating_since, moment,
                    f"水位低于目标下限 {low:g} cm 后复水至 {high:g} cm。",
                ))
                irrigating_since = None
        elif can_irrigate and level < low:
            if pending_irrigation is None:
                pending_irrigation = moment + timedelta(hours=irrigation_delay)
            elif moment >= pending_irrigation:
                irrigating_since = moment
                pending_irrigation = None
        else:
            pending_irrigation = None

        # 排水
        margin = 0.0 if code in {"mid_season_drying", "maturity"} else DRAIN_MARGIN_CM
        if draining_since is not None:
            level -= DRAINAGE_RATE_CM_H * persona.drainage_efficiency
            if level <= high:
                events.append(ManagementEvent(
                    "drainage", "排水", draining_since, moment,
                    f"水位高于目标上限 {high:g} cm，排水至目标区间。",
                ))
                draining_since = None
        elif level > high + margin and irrigating_since is None:
            if pending_drain is None:
                pending_drain = moment + timedelta(hours=persona.drainage_delay_h)
            elif moment >= pending_drain:
                draining_since = moment
                pending_drain = None
        else:
            pending_drain = None

        level = max(-25.0, min(25.0, level))
        levels.append(round(level, 2))
        targets.append((code, low, high))

        stage = growth.stage_on(day)
        if stage in SENSITIVE_STAGES and code not in {"mid_season_drying", "maturity"} and level < low:
            stress[day] = stress.get(day, 0) + 1

    return WaterResult(levels=levels, targets=targets, events=events, stress_hours=stress)
