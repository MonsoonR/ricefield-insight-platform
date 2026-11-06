# API 文档

> 2026-11-06 纠偏：本文分"当前已实现"和"v2 规划（未实现）"两部分。规划接口在实现时可调整字段细节，但调整必须先改本文档。

## 设计原则

- API 主线是"数字孪生场景查询"，不提供 Excel 导入、导入报告或后端文件导出接口。
- 所有接口默认使用当前场景 `demo-ricefield-2025`，支持可选 `scenario_id` 校验。
- 时间统一 ISO 8601，带 `+08:00` 时区；仅日期的参数用 `YYYY-MM-DD`。
- 原始读数以长表保存，按日聚合由接口按指标字典的 `aggregation` 计算。
- 不存在的场景、地块、设备或指标返回 404，使用中文错误：`{"detail": "未找到场景：not-found"}`。

## 当前已实现（2026-11-06）

| 接口 | 用途 |
|---|---|
| `GET /api/health` | 健康检查 |
| `GET /api/scenarios` | 场景列表 |
| `GET /api/scenarios/current` | 当前场景 |
| `GET /api/scenarios/{scenario_id}` | 场景详情 |
| `GET /api/scenarios/{scenario_id}/overview` | 驾驶舱统计：场景、统计卡、健康分、默认指标与日期、质量计数、区域状态 |
| `GET /api/metrics` | 指标字典 |
| `GET /api/plots` | 地块列表 |
| `GET /api/dates` | 可用观测日期 |
| `GET /api/map/layers?metric_code&observed_at` | GeoJSON 图层；feature 属性含 `plot_id`、`plot_code`、`plot_name`、`region`、`metric_code`、`value`、`unit`、`observed_at`、`quality_flag`、`fill_color`、`batch_id`、`data_source_id` |
| `GET /api/plots/{plot_id}/summary` | 地块摘要 |
| `GET /api/plots/{plot_id}/series` | 地块趋势（按日） |
| `GET /api/analysis/correlation` | 占位接口 |
| `GET /api/analysis/metric-compare?metric_code&observed_at` | 按指标值排序的地块列表 |
| `GET /api/analysis/warnings` | 缺失、异常预警列表 |

已移除且不恢复：`/api/imports`、`/api/imports/{id}/report`、`/api/export/report`。报告导出在前端完成（浏览器打印、ECharts 导出图片）。

2026-11-06 WP1 后的变化（接口路径不变）：

- 数据来自 Mock v2：季节 2025-05-20 至 2025-09-30（134 天）、18 个指标；`maturity_prediction` 返回 404。
- 场景增加 `default_date`（2025-07-22）、`crop`，`data_mode` 为 `mock`。
- `/overview` 的 `default_metric_code` 为 `water_level`，`default_observed_at` 为场景默认日期；"预警数量"统计卡当前为数据质量问题数（6）；`quality_counts` 增加 `drift`。
- `/metrics` 每项增加 `level`、`priority`、`frequency`、`aggregation`、`stage_ranges`。
- `/plots` 每项增加 `area_mu`、`variety_name`、`transplant_date`、`device_ids`、`management_note`。
- 地图图层、地块摘要、趋势、指标对比均返回**按日聚合值**；气象指标在每个地块上返回相同的日值。`/analysis/metric-compare` 未传日期时默认场景默认日期。
- `quality_flag` 与 `warning_type` 增加 `drift`（漂移）；`/analysis/warnings` 返回 6 条合并后的质量问题（A03 离线 4 条、B01 毛刺 1 条、B04 漂移 1 条）。

当前限制：`fill_color` 仍由质量标记决定，不随数值变化；小时读数、设备、生育期、农事事件尚无接口（WP3）。

## v2 规划（未实现）

### 修改现有接口

**`GET /api/scenarios/{scenario_id}/overview`** 增加：

```json
{
  "data_mode": "mock",
  "season": {"start": "2025-05-20", "end": "2025-09-30", "crop": "寒地单季粳稻（模拟）"},
  "default_date": "2025-07-22",
  "default_metric_code": "water_level",
  "baseline_stage": {"stage_code": "jointing_booting", "stage_name": "拔节孕穗期"},
  "device_summary": {"total": 9, "online": 9, "offline": 0},
  "reminder_summary": {"open": 4, "by_level": {"info": 1, "attention": 2, "warning": 1, "critical": 0}}
}
```

`default_date`、`baseline_stage`、`device_summary`、`reminder_summary` 接受 `date` 参数，返回该日状态，用于历史回放。

**`GET /api/metrics`**：每个指标增加 `level`、`priority`、`frequency`、`aggregation`、`color_scale`、`stage_ranges`。

**`GET /api/plots`** 与 **`GET /api/plots/{plot_id}/summary`**：增加 `area_mu`、`variety_name`、`transplant_date`、`device_ids`、`current_stage`（按 `date` 参数）、`expected_heading_date`、`expected_maturity_date`。前端不得再写死这些字段。

**`GET /api/map/layers?metric_code&date`**：

- `value` 为该日聚合值，另给 `value_min`、`value_max`（小时指标）。
- `fill_color` 改为由连续色阶计算；`quality_flag` 只影响描边。
- 增加 `stage_code`、`open_reminder_count`、`max_reminder_level`。
- 图层增加 `legend`：

```json
{"type": "continuous", "metric_code": "water_level", "unit": "cm", "min": -20, "max": 15,
 "color_stops": [[-20, "#8a6a3f"], [0, "#e8e4d4"], [15, "#2b7fb8"]], "no_data_color": "#cfd6d1"}
```

**`GET /api/plots/{plot_id}/series?metric_code&start&end&granularity=day|hour`**：

- 点位：`{t, value, min, max, quality_flag}`。
- `water_level` 额外返回 `target_band`：按日的阶段目标区间，用于画目标带。
- 场景级指标（气象）请求时返回气象站数据。

**`GET /api/analysis/metric-compare`**：增加 `date` 与 `granularity`；返回结果增加 `scale_hint`（建议的坐标轴范围，避免柱状图从 0 开始导致看不出差异）。

### 新增接口

| 接口 | 用途 |
|---|---|
| `GET /api/devices?date` | 设备列表及该时刻状态、点位、电量、信号、最近上报 |
| `GET /api/devices/{device_id}` | 单个设备详情与近期上报统计 |
| `GET /api/weather/series?start&end&granularity` | 气象站气温、湿度、降水 |
| `GET /api/plots/{plot_id}/growth-stages` | 地块生育期记录、有效积温曲线、预计抽穗与成熟日期 |
| `GET /api/scenarios/{scenario_id}/timeline?start&end` | 时间轴数据：基准生育期分段、农事事件、每日提醒数量 |
| `GET /api/farm-events?plot_id&start&end&event_type` | 农事事件 |
| `GET /api/reminders?category&level&plot_id&start&end&status&date` | 智能提醒列表；`date` 表示"截至该日仍未解除" |
| `GET /api/reminders/{reminder_id}` | 提醒详情，含 `evidence` 引用的读数 |
| `GET /api/reminders/rules` | 规则清单（编码、条件、阈值、级别、依据），供系统说明和提示气泡使用 |
| `GET /api/analysis/trend-compare?metric_code&start&end&plot_ids&granularity` | 多地块趋势叠加对比 |

`GET /api/analysis/warnings` 保留兼容，实施 v2 后由 `GET /api/reminders?category=data_quality` 替代，前端迁移完成后删除。

**提醒条目示例**：

```json
{
  "reminder_id": "rem-A02-W01-20250719T0600",
  "rule_code": "W01",
  "category": "water",
  "level": "warning",
  "plot_id": "demo-ricefield-2025-A02",
  "device_id": "demo-ricefield-2025-FN-A02",
  "stage_code": "jointing_booting",
  "metric_code": "water_level",
  "triggered_at": "2025-07-19T06:00:00+08:00",
  "resolved_at": null,
  "observed_value": 0.6,
  "threshold": "≥ 2 cm（拔节孕穗期下限）",
  "title": "A02 水位低于拔节孕穗期下限",
  "message": "A02 田面水位已连续 9 小时低于 2 cm，当前 0.6 cm。",
  "suggestion": "检查进水口与田埂渗漏，适时复水。需结合田间实际确认。",
  "evidence": {"observation_ids": ["..."], "batch_id": "...", "data_source_id": "source-mock-field-node"}
}
```

### P1 加分接口

| 接口 | 用途 |
|---|---|
| `GET /api/realtime/latest?since` | 模拟实时模式：按演示时钟返回新读数，前端轮询 |
| `GET /api/analysis/irrigation-scenarios` | 情景推演：同一气象下"常规淹灌"与"干湿交替"的模拟用水量与水位过程对比 |

### 阶段 B（需单独确认）

| 接口 | 用途 |
|---|---|
| `POST /api/ingest/readings` | 真实设备上报（如最终选 MQTT，则由订阅服务写库，此接口作为补传通道） |
