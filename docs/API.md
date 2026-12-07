# API 文档

> 2026-11-06 WP3 后版本：v2 接口已实现。调整字段前先改本文档，并同步 `frontend/src/types/api.ts` 与后端测试（`backend/tests/test_mvp_api.py`、`test_api_v2.py`）。

## 设计原则

- API 主线是"数字孪生场景查询"，不提供 Excel 导入、导入报告或后端文件导出接口。
- 所有接口默认使用当前场景 `demo-ricefield-2025`，支持可选 `scenario_id` 校验。
- 时间统一 ISO 8601，带 `+08:00` 时区；仅日期的参数用 `YYYY-MM-DD`。
- 原始读数以长表保存；按日聚合由接口按指标字典的 `aggregation` 计算；气象指标在每个地块上返回同一组日值。
- 涉及"某一天状态"的接口接受日期参数用于历史回放；未传时用场景默认日期 2025-07-22。
- 不存在的场景、地块、设备、提醒或指标返回 404，使用中文错误：`{"detail": "未找到场景：not-found"}`。
- v2 新增接口目前只支持 Mock 数据后端；`APP_DATA_BACKEND=postgres` 时返回 501（阶段 B 补齐）。

已移除且不恢复：`/api/imports`、`/api/imports/{id}/report`、`/api/export/report`。报告导出在前端完成（浏览器打印、ECharts 导出图片）。

## 接口总览

| 接口 | 用途 |
|---|---|
| `GET /api/health` | 健康检查 |
| `GET /api/scenarios`、`/scenarios/current`、`/scenarios/{id}` | 场景；含 `default_date`、`crop`、`data_mode = mock` |
| `GET /api/scenarios/{id}/overview?date` | 驾驶舱：统计卡、质量计数、区域状态 + 回放状态 |
| `GET /api/scenarios/{id}/timeline?start_date&end_date&plot_id` | 时间轴：生育期分段、农事事件、每日活跃提醒数 |
| `GET /api/metrics` | 指标字典（含层级、优先级、频率、聚合方式、分阶段目标） |
| `GET /api/plots` | 地块列表（含面积、品种、插秧日期、设备） |
| `GET /api/dates?metric_code&plot_id` | 可用观测日期 |
| `GET /api/map/layers?metric_code&observed_at&region` | GeoJSON 图层 + 连续色阶图例 |
| `GET /api/plots/{id}/summary?date` | 地块摘要 + 生育期 |
| `GET /api/plots/{id}/series?metric_code&start_date&end_date&granularity` | 地块趋势（日 / 小时），水位带目标区间 |
| `GET /api/plots/{id}/growth-stages` | 生育期记录、有效积温曲线、预计抽穗 / 成熟 |
| `GET /api/devices?date`、`/devices/{device_id}?date` | 设备状态 |
| `GET /api/weather/series?start_date&end_date&granularity` | 气象站气温、湿度、降水 |
| `GET /api/farm-events?plot_id&event_type&start_date&end_date` | 农事事件 |
| `GET /api/reminders?date&category&level&plot_id&status&start_date&end_date` | 智能提醒 |
| `GET /api/reminders/rules` | 提醒规则清单 |
| `GET /api/reminders/{reminder_id}` | 提醒详情 + 证据读数 |
| `GET /api/analysis/metric-compare?metric_code&observed_at&region` | 当日地块排行 + 坐标轴建议 |
| `GET /api/analysis/trend-compare?metric_code&start_date&end_date&plot_ids&granularity` | 多地块趋势对比 |
| `GET /api/analysis/irrigation-scenarios?plot_id&awd_threshold_cm` | 情景推演（WP14）：同一气象下常规淹灌与干湿交替的模拟用水量、水量平衡与水位过程 |
| `GET /api/analysis/warnings` | 数据质量问题。**前端已不再调用**（WP9 起预警提醒页改用 `/reminders`，数据质量用 `/reminders?category=data_quality`）；后端暂保留并有测试，WP16 清理时决定是否删除 |
| `GET /api/analysis/correlation` | 占位接口 |

## 关键字段

### 驾驶舱 `/overview?date=2025-07-22`

在原有 `scenario`、`stat_cards`、`health_score`、`default_metric_code`（`water_level`）、`default_observed_at`、`quality_counts`、`region_status` 之外增加：

```json
{
  "data_mode": "mock",
  "season": {"start": "2025-05-20", "end": "2025-09-30", "crop": "寒地单季粳稻（模拟）"},
  "default_date": "2025-07-22",
  "as_of_date": "2025-07-22",
  "baseline_stage": {"stage_code": "jointing_booting", "stage_name": "拔节孕穗期"},
  "device_summary": {"total": 9, "online": 9, "offline": 0},
  "reminder_summary": {"open": 4, "by_level": {"warning": 2, "attention": 2}, "by_category": {"water": 2, "environment": 1, "growth_stage": 1}}
}
```

设备状态取该日 23:00；提醒取该日任一时刻未解除的。"预警数量"统计卡仍为数据质量问题数，保持旧页面兼容。

### 地图图层 `/map/layers`

- `fill_color` 按指标 `color_scale` 连续插值；色阶范围取整季数据（田面水位固定 −20 至 15 cm，0 cm 为中性色），保证回放时颜色可比。无值为 `#CFD6D1`。质量标记由前端用描边表达。
- feature 属性另含 `value_min`、`value_max`、`stage_code`、`stage_name`、`open_reminder_count`、`max_reminder_level`（按 `observed_at` 当日；未传时按默认日期）。提醒统计只计地块级提醒；冷害等场景级环境提醒覆盖全场，不逐块高亮，在概览与提醒接口中查看。
- 仅 `metric_code = water_level` 时，feature 属性另含当日目标区间 `target_min`、`target_max`、`target_name`（与 `/plots/{id}/series` 的 `target_band` 同源，含低温深水护胎等动态调整；2026-11-14 新增，驾驶舱地块列表据此显示"在目标内 / 偏低 / 偏高"）。其他指标不返回这三个字段。
- `legend`：`type = continuous`、`min`、`max`、`color_stops: [[数值, 颜色], ...]`、`no_data_color`。

### 地块摘要 `/plots/{id}/summary?date`

传 `date` 时，最新观测只取截至该日的数据。另含 `as_of_date`、`current_stage`、`current_stage_name`、`expected_heading_date`、`expected_maturity_date`。

### 趋势 `/plots/{id}/series`

- `granularity=day`（默认）：点位含 `value`、`value_min`、`value_max`。
- `granularity=hour`：小时指标返回原始读数，点位含 `observed_time`；日频指标仍按日返回。
- 田面水位返回 `target_band: [{date, target_code, target_name, min, max}]`，口径与提醒规则一致（分阶段目标 + 晒田 / 断水 / 深水护胎农事记录）。

### 指标对比 `/analysis/metric-compare`

另含 `scale_hint: {min, max}`：数据范围外扩 15%，前端排行图用它设坐标轴，避免从 0 开始导致柱子一样高。

### 提醒 `/reminders`

```json
{
  "reminder_id": "rem-A02-W01-20250721T2300",
  "rule_code": "W01",
  "category": "water",
  "level": "warning",
  "plot_id": "demo-ricefield-2025-A02",
  "plot_code": "A02",
  "affected_plot_ids": ["demo-ricefield-2025-A02"],
  "device_id": "demo-ricefield-2025-FN-A02",
  "stage_code": "jointing_booting",
  "metric_code": "water_level",
  "triggered_at": "2025-07-21T23:00:00+08:00",
  "resolved_at": "2025-07-22T08:00:00+08:00",
  "observed_value": 0.9,
  "threshold": "≥ 2 cm（拔节孕穗期下限）",
  "title": "A02 水位低于拔节孕穗期下限",
  "message": "A02 田面水位自 07-21 18:00 起低于 2 cm，共 14 小时，最低 0.9 cm。",
  "suggestion": "检查进水口与田埂渗漏，适时复水。需结合田间实际确认。",
  "evidence": {"observation_ids": ["..."], "batch_id": "...", "data_source_id": "source-mock-field-node", "issue_id": null}
}
```

（数值为示例。）列表另含 `by_category`、`by_level`，按触发时间倒序。`date` 表示该日活跃；`status=open|resolved` 以该日 23:00 为参照。环境类提醒 `plot_id` 为空，受影响地块见 `affected_plot_ids`。详情接口返回规则定义与 `evidence_readings`（读数时间、值、质量标记）。

### 时间轴 `/scenarios/{id}/timeline`

返回对照田 A01 的生育期分段 `baseline_stages`、指定地块的 `plot_stages`、`events`（不传 `plot_id` 时去掉日常复水 / 排水，只留关键农事；传 `plot_id` 时返回该地块全部事件 + 场景级事件）、`reminder_counts`（每日活跃提醒数及级别分布）。

### 情景推演 `/analysis/irrigation-scenarios`

参数：`plot_id`（水位过程展示的地块，默认 A01）、`awd_threshold_cm`（干湿交替落干深度，只接受 10 / 15 / 20，默认 15，其他值返回 422）。地块不存在返回 404。

| 字段 | 说明 |
|---|---|
| `strategies[]` | `continuous_flooding`（常规淹灌）、`awd`（干湿交替）的名称与规则文字 |
| `field[]` | 每种策略的全场合计：`irrigation_m3`、`irrigation_count`、`irrigation_mm` / `rainfall_mm` / `evapotranspiration_mm` / `percolation_mm` / `drainage_mm` / `storage_change_mm`（按地块面积加权水深）、`no_standing_water_hours`、`root_stress_hours`（8 块合计） |
| `saving` | 干湿交替相对常规淹灌的节省量：`irrigation_m3`、`irrigation_mm`、`irrigation_percent`、`irrigation_count`（正数为节省） |
| `plots[]` | 分地块：面积、两种策略合计、`saving` |
| `series` | 选中地块逐时水位：`start` + `step_hours`，`levels[]` 每种策略一组 `values`（第 i 个值对应 start + i 小时） |
| `phases[]` | 选中地块两种策略的管理阶段段落（插秧前泡田、淹灌、返青浅水、干湿交替、分蘖末晒田、深水护胎、抽穗扬花浅水、成熟前断水） |
| `daily[]` | 每日降水与全场累计灌水量（按策略） |
| `assumptions[]` | 推演假设与边界（理想执行、根层缺水口径、不估算产量等） |

结果为模型推演，非实测；计算规则见 `docs/IMPORT_GUIDE.md`"情景推演"。

## P1 加分接口（未实现）

| 接口 | 用途 |
|---|---|
| `GET /api/realtime/latest?since` | 模拟实时模式：按演示时钟返回新读数，前端轮询 |

## 阶段 B（需单独确认）

| 接口 | 用途 |
|---|---|
| `POST /api/ingest/readings` | 真实设备上报（如最终选 MQTT，则由订阅服务写库，此接口作为补传通道） |
