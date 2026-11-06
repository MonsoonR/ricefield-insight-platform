"""连续色阶：按指标的 color_scale 把数值映射成颜色，色标与 docs/DESIGN_SYSTEM.md 一致。

范围取整季数据的最小 / 最大值（田面水位用固定刻度），保证回放时不同日期的颜色可比。
"""

from __future__ import annotations

from collections.abc import Iterable

from app.schemas.data_model import Metric

NO_DATA_COLOR = "#CFD6D1"

COLOR_STOPS: dict[str, list[str]] = {
    "dry-wet": ["#8A6A3F", "#D9C9A3", "#EEF0E6", "#8CC3DF", "#2B7FB8"],
    "cool-warm": ["#3B7BBF", "#F1EFE6", "#D9622B"],
    "rain": ["#F4F8FB", "#2B6CB0"],
    "red-yellow-green": ["#C0532B", "#E3B23C", "#2E8B57"],
    "green-yellow-red": ["#2E8B57", "#E3B23C", "#C0532B"],
}

# 田面水位：0 cm（田面）落在中性色，负值偏棕、正值偏蓝。
FIXED_STOPS: dict[str, list[tuple[float, str]]] = {
    "water_level": [(-20.0, "#8A6A3F"), (-8.0, "#D9C9A3"), (0.0, "#EEF0E6"), (6.0, "#8CC3DF"), (15.0, "#2B7FB8")],
}


def build_stops(metric: Metric, values: Iterable[float | int | None]) -> list[tuple[float, str]]:
    if metric.metric_code in FIXED_STOPS:
        return FIXED_STOPS[metric.metric_code]
    colors = COLOR_STOPS.get(metric.color_scale, COLOR_STOPS["red-yellow-green"])
    numbers = [float(value) for value in values if value is not None]
    if numbers:
        low, high = min(numbers), max(numbers)
    else:
        low, high = metric.normal_range.min, metric.normal_range.max
    if high - low < 1e-9:
        high = low + 1.0
    step = (high - low) / (len(colors) - 1)
    return [(round(low + step * index, metric.precision + 1), color) for index, color in enumerate(colors)]


def color_for(value: float | int | None, stops: list[tuple[float, str]]) -> str:
    if value is None:
        return NO_DATA_COLOR
    number = float(value)
    if number <= stops[0][0]:
        return stops[0][1]
    if number >= stops[-1][0]:
        return stops[-1][1]
    for (v0, c0), (v1, c1) in zip(stops, stops[1:]):
        if v0 <= number <= v1:
            ratio = (number - v0) / (v1 - v0) if v1 > v0 else 0.0
            return _mix(c0, c1, ratio)
    return stops[-1][1]


def _mix(start: str, end: str, ratio: float) -> str:
    a = [int(start[index:index + 2], 16) for index in (1, 3, 5)]
    b = [int(end[index:index + 2], 16) for index in (1, 3, 5)]
    mixed = [round(x + (y - x) * ratio) for x, y in zip(a, b)]
    return "#" + "".join(f"{channel:02X}" for channel in mixed)
