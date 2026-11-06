"""过程孪生：有效积温、生育期估计、长势与调查 / 化验指标。"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, timedelta
from math import exp

from app.services.mock import config
from app.services.mock.weather import WeatherSeries


@dataclass
class PlotGrowth:
    persona: config.PlotPersona
    gdd: dict[date, float]  # 物理有效积温（插秧日起），插秧前无值
    stage_starts: dict[str, date]  # 阶段编码 → 起始日
    thresholds: dict[str, float]
    water_stress_hours: dict[date, int] = field(default_factory=dict)

    @property
    def maturity_gdd(self) -> float:
        return self.thresholds["maturity"]

    def stage_on(self, day: date) -> str:
        if day < self.persona.transplant_date:
            return "pre_transplant"
        current = "recovering"
        for code, _, _ in config.STAGES:
            start = self.stage_starts.get(code)
            if start is not None and start <= day:
                current = code
        return current

    def drying_window(self) -> tuple[date, date] | None:
        start = self.stage_starts.get("jointing_booting")
        if start is None:
            return None
        return start - timedelta(days=config.DRYING_WINDOW_DAYS), start - timedelta(days=1)

    def final_drainage_start(self) -> date | None:
        start = self.stage_starts.get("maturity")
        if start is None:
            return None
        return start - timedelta(days=config.FINAL_DRAINAGE_DAYS)

    def progress(self, day: date) -> float | None:
        value = self.gdd.get(day)
        if value is None:
            return None
        return value * self.persona.development_factor / self.maturity_gdd


def _cumulative_gdd(weather: WeatherSeries, transplant: date) -> dict[date, float]:
    total = 0.0
    result: dict[date, float] = {}
    for day in config.season_days():
        if day < transplant:
            continue
        total += max(weather.daily_mean_temperature[day] - config.GDD_BASE_TEMPERATURE, 0.0)
        result[day] = total
    return result


def stage_thresholds(weather: WeatherSeries) -> dict[str, float]:
    """以基准地块 A01 在日历各阶段起始日的积温作为本季阈值。"""
    baseline = _cumulative_gdd(weather, config.SEASON_START)
    return {code: baseline[start] for code, _, start in config.STAGES if code != "recovering"}


def build_plot_growth(weather: WeatherSeries) -> dict[str, PlotGrowth]:
    thresholds = stage_thresholds(weather)
    result: dict[str, PlotGrowth] = {}
    for persona in config.PERSONAS:
        gdd = _cumulative_gdd(weather, persona.transplant_date)
        starts: dict[str, date] = {"recovering": persona.transplant_date}
        for code, _, _ in config.STAGES:
            if code == "recovering":
                continue
            target = thresholds[code]
            reached = next(
                (day for day, value in gdd.items() if value * persona.development_factor >= target),
                None,
            )
            if reached is not None:
                starts[code] = reached
        result[persona.code] = PlotGrowth(persona=persona, gdd=gdd, stage_starts=starts, thresholds=thresholds)
    return result


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + exp(-x))


def crop_growth_index(growth: PlotGrowth, day: date, stress_penalty: float, rng: random.Random) -> float | None:
    p = growth.progress(day)
    if p is None:
        return None
    value = 0.15 + 0.73 * _sigmoid((p - 0.33) / 0.1) - 0.12 * _sigmoid((p - 0.88) / 0.04)
    value += growth.persona.growth_offset - stress_penalty + rng.gauss(0, 0.008)
    return round(min(1.0, max(0.05, value)), 2)


def survey_values(growth: PlotGrowth, day: date, rng: random.Random) -> dict[str, float] | None:
    p = growth.progress(day)
    if p is None:
        return None
    offset = growth.persona.growth_offset
    height = 18 + 82 * _sigmoid((p - 0.35) / 0.09) + offset * 60 + rng.gauss(0, 1.2)
    lai = 0.4 + 5.2 * _sigmoid((p - 0.3) / 0.08) - 1.6 * _sigmoid((p - 0.8) / 0.06) + offset * 4 + rng.gauss(0, 0.1)
    spad = 36 + 8 * _sigmoid((p - 0.25) / 0.08) - 12 * _sigmoid((p - 0.82) / 0.06) + offset * 20 + rng.gauss(0, 0.6)
    return {
        "plant_height": round(max(10.0, height), 1),
        "leaf_area_index": round(max(0.2, lai), 2),
        "chlorophyll": round(spad, 1),
    }


@dataclass(frozen=True)
class LabBaseline:
    nitrogen: float
    phosphorus: float
    potassium: float
    ph: float
    organic_matter: float
    soluble_total_salt: float


def lab_baselines() -> dict[str, LabBaseline]:
    rng = random.Random(config.RANDOM_SEED + 7)
    result = {}
    for persona in config.PERSONAS:
        result[persona.code] = LabBaseline(
            nitrogen=rng.uniform(100, 135),
            phosphorus=rng.uniform(16, 28),
            potassium=rng.uniform(110, 150),
            ph=rng.uniform(6.2, 6.8),
            organic_matter=rng.uniform(26, 33),
            soluble_total_salt=rng.uniform(0.35, 0.7),
        )
    return result


def lab_values(baseline: LabBaseline, round_index: int, rng: random.Random) -> dict[str, float]:
    decline = 1 - 0.06 * round_index
    return {
        "nitrogen": round(baseline.nitrogen * decline + rng.gauss(0, 2), 1),
        "phosphorus": round(baseline.phosphorus * (1 - 0.03 * round_index) + rng.gauss(0, 0.6), 1),
        "potassium": round(baseline.potassium * (1 - 0.04 * round_index) + rng.gauss(0, 2.5), 1),
        "ph": round(baseline.ph + rng.gauss(0, 0.05), 2),
        "organic_matter": round(baseline.organic_matter - 0.3 * round_index + rng.gauss(0, 0.3), 1),
        "soluble_total_salt": round(baseline.soluble_total_salt + rng.gauss(0, 0.03), 2),
    }
