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


def device_battery(code: str, moment: datetime) -> int:
    """电量每天约下降 0.5%，维护后回到 100%。"""
    reset = datetime(config.SEASON_START.year, config.SEASON_START.month, config.SEASON_START.day, tzinfo=config.TZ)
    if code == "A03" and moment >= config.A03_MAINTENANCE_AT:
        reset = config.A03_MAINTENANCE_AT
    if code == "B04" and moment >= config.B04_MAINTENANCE_AT:
        reset = config.B04_MAINTENANCE_AT
    days = (moment - reset).total_seconds() / 86400
    return max(5, round(100 - 0.5 * days))


def device_signal(code: str, moment: datetime) -> int:
    rng = random.Random(f"{code}-{moment.isoformat()}")
    return -70 - rng.randint(0, 25)
