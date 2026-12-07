"""田间节点小时读数：水位、水温、土温、土壤含水率，以及注入的质量问题。"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime

from app.services.mock import config
from app.services.mock.weather import WeatherSeries


@dataclass
class Reading:
    moment: datetime
    value: float | None
    quality_flag: str = "normal"


def _lagged(series: list[float], index: int, lag: int) -> float:
    return series[max(0, index - lag)]


def build_field_node_readings(
    code: str,
    levels: list[float],
    weather: WeatherSeries,
) -> dict[str, list[Reading]]:
    rng = random.Random(f"{config.RANDOM_SEED}-{code}-node")
    water_level: list[Reading] = []
    water_temperature: list[Reading] = []
    soil_temperature: list[Reading] = []
    soil_moisture: list[Reading] = []

    for index, moment in enumerate(weather.hours):
        day_mean = weather.daily_mean_temperature[moment.date()]
        level = levels[index]
        air = _lagged(weather.air_temperature, index, 2)
        if level > 0:
            water_t = day_mean + 1.5 + 0.55 * (air - day_mean)
        else:
            water_t = day_mean + 2.0 + 0.8 * (air - day_mean)
        soil_t = day_mean + 1.0 + 0.3 * (_lagged(weather.air_temperature, index, 4) - day_mean)
        moisture = 51.0 if level >= 0 else 51.0 + 1.1 * level

        water_level.append(Reading(moment, round(level + rng.gauss(0, 0.15), 1)))
        water_temperature.append(Reading(moment, round(water_t + rng.gauss(0, 0.15), 1)))
        soil_temperature.append(Reading(moment, round(soil_t + rng.gauss(0, 0.1), 1)))
        soil_moisture.append(Reading(moment, round(min(53.0, max(28.0, moisture + rng.gauss(0, 0.4))), 1)))

    readings = {
        "water_level": water_level,
        "water_temperature": water_temperature,
        "soil_temperature": soil_temperature,
        "soil_moisture": soil_moisture,
    }
    _inject_quality_events(code, readings)
    return readings


def _inject_quality_events(code: str, readings: dict[str, list[Reading]]) -> None:
    if code == "A03":
        start, end = config.A03_OFFLINE
        for series in readings.values():
            for reading in series:
                if start <= reading.moment <= end:
                    reading.value = None
                    reading.quality_flag = "missing"
    if code == "B01":
        for reading in readings["water_level"]:
            if reading.moment == config.B01_SPIKE_AT:
                reading.value = config.B01_SPIKE_VALUE
                reading.quality_flag = "outlier"
    if code == "B04":
        start, end = config.B04_DRIFT
        for reading in readings["water_temperature"]:
            if start <= reading.moment <= end and reading.value is not None:
                hours = (reading.moment - start).total_seconds() / 3600
                reading.value = round(reading.value + config.B04_DRIFT_PER_DAY * hours / 24, 1)
                reading.quality_flag = "drift"


# 各节点季初电量与日耗电不同（电池批次、信号强弱、上报重试次数不同），避免整齐划一。
# 取值保证整季结束时仍高于 D02 的 20% 阈值。
BATTERY_PROFILE: dict[str, tuple[float, float]] = {
    "A01": (98, 0.42), "A02": (95, 0.47), "A03": (100, 0.50), "A04": (97, 0.38),
    "B01": (93, 0.44), "B02": (99, 0.49), "B03": (96, 0.40), "B04": (91, 0.46),
}


def device_battery(code: str, moment: datetime) -> int:
    """电量按节点各自的日耗电线性下降，维护后回到 100%。"""
    start_pct, per_day = BATTERY_PROFILE.get(code, (100, 0.5))
    reset = datetime(config.SEASON_START.year, config.SEASON_START.month, config.SEASON_START.day, tzinfo=config.TZ)
    if code == "A03" and moment >= config.A03_MAINTENANCE_AT:
        reset, start_pct = config.A03_MAINTENANCE_AT, 100
    if code == "B04" and moment >= config.B04_MAINTENANCE_AT:
        reset, start_pct = config.B04_MAINTENANCE_AT, 100
    days = (moment - reset).total_seconds() / 86400
    return max(5, round(start_pct - per_day * days))


def device_signal(code: str, moment: datetime) -> int:
    rng = random.Random(f"{code}-{moment.isoformat()}")
    return -70 - rng.randint(0, 25)
