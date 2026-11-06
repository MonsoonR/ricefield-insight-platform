"""原始观测（小时 / 单次）→ 按日聚合。

- 聚合方式取指标字典的 aggregation（mean / sum / last）。
- 异常值（outlier / error）不参与数值计算，但当天质量标记保留最严重的一种，问题不被隐藏。
- 场景级指标（气象站）按地块展开，便于地块维度的查询接口直接使用。
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from datetime import date

from app.schemas.data_model import DailyMetricValue, Metric, MetricObservation, Plot

FLAG_PRIORITY = {"normal": 0, "missing": 1, "drift": 2, "outlier": 3, "error": 4}
EXCLUDED_FROM_VALUE = {"outlier", "error"}


def aggregate_daily(
    observations: Iterable[MetricObservation],
    *,
    plots: list[Plot],
    metrics: dict[str, Metric],
) -> list[DailyMetricValue]:
    groups: dict[tuple[str, str, date], list[MetricObservation]] = defaultdict(list)
    for record in observations:
        owner = record.plot_id or record.device_id or "scenario"
        groups[(owner, record.metric_code, record.observed_at.date())].append(record)

    result: list[DailyMetricValue] = []
    for (_, metric_code, day), records in groups.items():
        metric = metrics[metric_code]
        records.sort(key=lambda item: item.observed_at)
        worst = max(records, key=lambda item: FLAG_PRIORITY.get(item.quality_flag, 0)).quality_flag
        valid = [
            record.value for record in records
            if record.value is not None and record.quality_flag not in EXCLUDED_FROM_VALUE
        ]
        value = _aggregate(valid, metric)
        value_min = round(min(valid), metric.precision) if valid else None
        value_max = round(max(valid), metric.precision) if valid else None
        first = records[0]
        targets = [first.plot_id] if first.plot_id else [plot.plot_id for plot in plots]
        codes = {plot.plot_id: plot.plot_code for plot in plots}
        for plot_id in targets:
            result.append(
                DailyMetricValue.model_construct(
                    id=f"{plot_id}-{metric_code}-{day.isoformat()}",
                    plot_id=plot_id,
                    plot_code=codes[plot_id],
                    device_id=first.device_id,
                    metric_code=metric_code,
                    value=value,
                    value_min=value_min,
                    value_max=value_max,
                    sample_count=len(valid),
                    unit=metric.unit,
                    observed_at=day,
                    batch_id=first.batch_id,
                    data_source_id=first.data_source_id,
                    quality_flag=worst,
                )
            )
    result.sort(key=lambda item: (item.plot_id, item.metric_code, item.observed_at))
    return result


def _aggregate(values: list[float], metric: Metric) -> float | None:
    if not values:
        return None
    if metric.aggregation == "sum":
        total = sum(values)
    elif metric.aggregation == "last":
        total = values[-1]
    else:
        total = sum(values) / len(values)
    return round(total, metric.precision)
