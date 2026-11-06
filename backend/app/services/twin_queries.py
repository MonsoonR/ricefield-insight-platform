"""v2 查询公共部分：索引、色阶范围、生育期、设备状态、提醒统计、目标带。

均基于 Mock v2 bundle 与默认提醒集合，并缓存；阶段 B 接入数据库后在此替换数据来源。
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from functools import lru_cache

from app.core.metric_dictionary import get_metric_by_code
from app.schemas.data_model import DailyMetricValue, Device, MetricObservation, Reminder
from app.schemas.mvp_api import SeriesPoint, TargetBandPoint
from app.services.color_scale import NO_DATA_COLOR, build_stops  # noqa: F401  NO_DATA_COLOR 供调用方复用
from app.services.mock import build_mock_bundle, config, device_states_at
from app.services.reminders import build_default_reminders, reminders_active_on, water_target_band

LEVEL_ORDER = {"info": 0, "attention": 1, "warning": 2, "critical": 3}


@lru_cache(maxsize=1)
def daily_index() -> dict[tuple[str, str], list[DailyMetricValue]]:
    table: dict[tuple[str, str], list[DailyMetricValue]] = defaultdict(list)
    for record in build_mock_bundle().daily_values:
        table[(record.plot_id, record.metric_code)].append(record)
    return dict(table)


@lru_cache(maxsize=1)
def raw_index() -> dict[tuple[str, str], list[MetricObservation]]:
    """键为 (地块编号或设备 ID, 指标编码)。"""
    table: dict[tuple[str, str], list[MetricObservation]] = defaultdict(list)
    for record in build_mock_bundle().observations:
        table[(record.plot_code or record.device_id or "", record.metric_code)].append(record)
    return dict(table)


@lru_cache(maxsize=1)
def observation_by_id() -> dict[str, MetricObservation]:
    return {record.id: record for record in build_mock_bundle().observations}


@lru_cache(maxsize=64)
def legend_stops(metric_code: str) -> tuple[tuple[float, str], ...]:
    metric = get_metric_by_code(metric_code)
    values = [record.value for record in build_mock_bundle().daily_values if record.metric_code == metric_code]
    return tuple(build_stops(metric, values))


def end_of_day(day: date) -> datetime:
    return datetime.combine(day, time(23, 0), tzinfo=config.TZ)


def plot_code_of(plot_id: str) -> str:
    return plot_id.rsplit("-", 1)[-1]


def stage_on(plot_code: str, day: date) -> tuple[str, str]:
    records = sorted(
        (record for record in build_mock_bundle().growth_stages if record.plot_code == plot_code),
        key=lambda record: record.start_date,
    )
    current = "pre_transplant"
    for record in records:
        if record.start_date <= day:
            current = record.stage_code
    return current, config.STAGE_NAMES.get(current, current)


def expected_dates(plot_code: str) -> tuple[date | None, date | None]:
    starts = {
        record.stage_code: record.start_date
        for record in build_mock_bundle().growth_stages
        if record.plot_code == plot_code
    }
    return starts.get("heading_flowering"), starts.get("maturity")


def device_states(day: date) -> list[Device]:
    return device_states_at(build_mock_bundle().device_last_seen, end_of_day(day))


def active_reminders(day: date) -> list[Reminder]:
    return reminders_active_on(build_default_reminders(), day)


def plot_reminder_stats(day: date) -> dict[str, tuple[int, str | None]]:
    """只统计地块级提醒；冷害等场景级环境提醒覆盖全场，放在概览与详情里展示，不在地图上逐块高亮。"""
    stats: dict[str, tuple[int, str | None]] = {}
    for item in active_reminders(day):
        if item.plot_id is None:
            continue
        for plot_id in item.affected_plot_ids:
            count, level = stats.get(plot_id, (0, None))
            if level is None or LEVEL_ORDER[item.level] > LEVEL_ORDER[level]:
                level = item.level
            stats[plot_id] = (count + 1, level)
    return stats


def count_reminders(items: list[Reminder]) -> tuple[dict[str, int], dict[str, int]]:
    return dict(Counter(item.category for item in items)), dict(Counter(item.level for item in items))


def target_band_points(plot_code: str, days: list[date]) -> list[TargetBandPoint]:
    points = []
    for day in days:
        target, low, high = water_target_band(plot_code, day)
        points.append(TargetBandPoint(
            date=day, target_code=target, target_name=config.STAGE_NAMES.get(target, target), min=low, max=high,
        ))
    return points


def hourly_points(owner: str, metric_code: str, start: date | None, end: date | None) -> list[SeriesPoint]:
    points = []
    for record in raw_index().get((owner, metric_code), []):
        day = record.observed_at.date()
        if (start and day < start) or (end and day > end):
            continue
        points.append(SeriesPoint(
            observed_at=day,
            observed_time=record.observed_at,
            value=record.value,
            quality_flag=record.quality_flag,
            batch_id=record.batch_id,
            data_source_id=record.data_source_id,
        ))
    return points


def season_days(start: date | None = None, end: date | None = None) -> list[date]:
    first = max(start or config.SEASON_START, config.SEASON_START)
    last = min(end or config.SEASON_END, config.SEASON_END)
    return [first + timedelta(days=offset) for offset in range((last - first).days + 1)]
