"""气象站小时数据：气温、空气湿度、降水。"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, datetime
from math import cos, pi

from app.services.mock import config


@dataclass(frozen=True)
class WeatherSeries:
    hours: list[datetime]
    air_temperature: list[float]
    air_humidity: list[float]
    rainfall: list[float]
    daily_mean_temperature: dict[date, float]
    daily_rainfall: dict[date, float]

    def hour_index(self, moment: datetime) -> int:
        return int((moment - self.hours[0]).total_seconds() // 3600)


def _interpolate_anchor(day: date) -> float:
    anchors = config.TEMPERATURE_ANCHORS
    if day <= anchors[0][0]:
        return anchors[0][1]
    for (d0, t0), (d1, t1) in zip(anchors, anchors[1:]):
        if d0 <= day <= d1:
            span = (d1 - d0).days
            return t0 + (t1 - t0) * (day - d0).days / span
    return anchors[-1][1]


def _hourly_rain(day: date, hour: int) -> float:
    total = 0.0
    for rain_day, start, duration, amount in config.RAIN_EVENTS:
        if rain_day == day and start <= hour < start + duration:
            # 中间强、两头弱
            position = (hour - start + 0.5) / duration
            weight = 0.6 + 0.8 * (1 - abs(position - 0.5) * 2)
            norm = sum(
                0.6 + 0.8 * (1 - abs((k + 0.5) / duration - 0.5) * 2) for k in range(duration)
            )
            total += amount * weight / norm
    return round(total, 2)


def _diurnal(hour: int, t_min: float, t_max: float) -> float:
    """05:00 最低、14:00 最高的两段余弦。"""
    if 5 <= hour <= 14:
        return t_min + (t_max - t_min) * (1 - cos(pi * (hour - 5) / 9)) / 2
    elapsed = (hour - 14) % 24
    return t_max - (t_max - t_min) * (1 - cos(pi * elapsed / 15)) / 2


def build_weather() -> WeatherSeries:
    rng = random.Random(config.RANDOM_SEED + 1)
    days = config.season_days()
    rain_days = {item[0] for item in config.RAIN_EVENTS}

    day_mean: dict[date, float] = {}
    noise = 0.0
    for day in days:
        noise = 0.7 * noise + rng.gauss(0, 0.9)
        mean = _interpolate_anchor(day) + noise
        if day in rain_days:
            mean -= 1.2
        if day in config.COLD_SPELL:
            mean = config.COLD_SPELL[day]
        day_mean[day] = mean

    hours = config.season_hours()
    temperature: list[float] = []
    humidity: list[float] = []
    rainfall: list[float] = []
    for moment in hours:
        day = moment.date()
        mean = day_mean[day]
        amplitude = 5.0 if day in rain_days else 9.0 + rng.uniform(-0.8, 0.8)
        if day in config.COLD_SPELL:
            amplitude = 6.0
        value = _diurnal(moment.hour, mean - amplitude / 2, mean + amplitude / 2) + rng.gauss(0, 0.25)
        temperature.append(round(value, 1))

        rain = _hourly_rain(day, moment.hour)
        rainfall.append(rain)
        base = 91.0 if day in rain_days else 77.0
        rh = base - 2.3 * (value - mean) + rng.gauss(0, 1.5)
        if rain > 0:
            rh = 96.0 + rng.uniform(0, 3)
        humidity.append(round(min(99.0, max(40.0, rh)), 0))

    daily_mean_temperature: dict[date, float] = {}
    daily_rainfall: dict[date, float] = {}
    for index, day in enumerate(days):
        block = temperature[index * 24:(index + 1) * 24]
        daily_mean_temperature[day] = sum(block) / len(block)
        daily_rainfall[day] = round(sum(rainfall[index * 24:(index + 1) * 24]), 1)

    return WeatherSeries(
        hours=hours,
        air_temperature=temperature,
        air_humidity=humidity,
        rainfall=rainfall,
        daily_mean_temperature=daily_mean_temperature,
        daily_rainfall=daily_rainfall,
    )
