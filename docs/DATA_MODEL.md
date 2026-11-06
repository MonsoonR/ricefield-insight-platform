# 数据模型

> 2026-11-06 纠偏：新增设备、生育期、农事事件、智能提醒等实体，观测时间精度从"日"改为"时"。下文先写建模原则，再分"当前已实现"和"v2 目标"两部分。

## 建模原则

所有数据都必须能回答：属于哪个场景、哪块地（或哪台设备）、哪个指标、什么时间、哪个批次、哪个来源、质量状态是什么。

- Mock 数据与真实设备数据使用**同一套结构**，只用 `DataSource.source_type` 区分。
- 观测保持长表；聚合（按日、按区域）在服务层完成，不另存宽表。
- 提醒与质量问题都必须能追溯到触发它的观测记录。

## 当前已实现（2026-11-06 WP1）

`backend/app/schemas/data_model.py` 已实现下文 v2 中除 `ReminderRule`、`Reminder` 以外的实体与字段：

| 实体 | 状态 |
|---|---|
| `TwinScenario` | 已扩展 `default_date`、`crop`；`data_mode = "mock"`；季节范围用 `date_range` 表达 |
| `Plot` | 已扩展 `area_mu`、`variety_name`、`transplant_date`、`device_ids`、`management_note` |
| `Device`、`GeoPoint` | 已实现；Mock 中 8 个田间节点 + 1 个气象站，`device_states_at()` 可求任意时刻状态 |
| `Metric` | 已扩展 `level`、`priority`、`frequency`、`aggregation`、`stage_ranges` |
| `MetricObservation` | 原始长表：`observed_at` 为带时区时间，增加 `device_id`；气象站读数 `plot_id` 为空 |
| `DailyMetricValue` | 新增：按日聚合值（含 `value_min`、`value_max`、`sample_count`），现有查询接口基于它；气象指标按地块展开 |
| `ObservationBatch` | Mock 按"来源 × 日"生成批次，如 `batch-mock-field-node-20250720` |
| `DataSource` | 7 个来源：边界、田间节点、气象站、调查、化验、农事记录、派生计算 |
| `DataQualityIssue` | 已扩展 `device_id`、`started_at`、`ended_at`；连续异常读数合并为一条；`QualityFlag` 增加 `drift` |
| `GrowthStageRecord`、`FarmEvent` | 已实现 |
| `ReminderRule`、`Reminder`、`ReminderEvidence` | 已实现（WP2）；`Reminder` 比下文多一个 `affected_plot_ids`，用于场景级提醒（如冷害）列出受影响地块 |

WP3 已通过 API 开放设备、气象、生育期、时间轴、农事事件和提醒，见 `docs/API.md`。`DatabaseDataStore` 暂按日聚合结构读取旧表。

## v2 目标

### 实体总览

| 实体 | 状态 | 说明 |
|---|---|---|
| `TwinScenario` | 扩展 | 增加季节范围、默认日期、数据模式（`mock` / `device`）、演示时钟 |
| `Plot` | 扩展 | 增加面积、品种、插秧日期、所属设备等画像字段 |
| `Device` | 新增 | 田间节点、气象站等设备及其状态 |
| `Metric` | 扩展 | 增加层级、优先级、频率、聚合方式、阶段目标区间 |
| `MetricObservation` | 扩展 | `observed_at` 改为带时区的时间；增加 `device_id` |
| `ObservationBatch` | 保留 | Mock 按生成批次；真实设备按上报批次 |
| `DataSource` | 扩展 | 来源类型增加 Mock 传感器、Mock 气象、Mock 调查、Mock 农事、设备上报、人工录入 |
| `DataQualityIssue` | 扩展 | 增加设备离线、漂移类型 |
| `GrowthStageRecord` | 新增 | 地块生育期估计记录 |
| `FarmEvent` | 新增 | 农事事件（插秧、复水、晒田、巡查、设备维护等） |
| `ReminderRule` | 新增 | 提醒规则定义（配置，不必入库） |
| `Reminder` | 新增 | 智能提醒实例 |

### 字段

**`TwinScenario`（扩展字段）**

| 字段 | 类型 | 说明 |
|---|---|---|
| `season_start` / `season_end` | date | 本季观测范围，演示默认 2025-05-20 至 2025-09-30 |
| `default_date` | date | 首次打开时的回放日期，演示默认 2025-07-22 |
| `data_mode` | `mock` \| `device` | 当前数据模式 |
| `crop` | string | 作物说明，如"寒地单季粳稻（模拟）" |

**`Plot`（扩展字段）**

| 字段 | 类型 | 说明 |
|---|---|---|
| `area_mu` | float | 由边界计算的面积（亩） |
| `variety_name` | string | 品种名称，Mock 阶段统一标"寒地粳稻（模拟）"，不冒用具体审定品种 |
| `transplant_date` | date | 插秧日期 |
| `device_ids` | string[] | 部署在该地块的设备 |
| `management_note` | string \| null | 管理说明（Mock 阶段可空） |

**`Device`**

| 字段 | 类型 | 说明 |
|---|---|---|
| `device_id` | string | 如 `demo-ricefield-2025-FN-A01` |
| `device_code` | string | 如 `FN-A01`、`WS-01` |
| `device_name` | string | 如"A01 田间节点""气象站" |
| `device_type` | `field_node` \| `weather_station` | 田间节点 / 气象站；摄像头等阶段 C 再加 |
| `plot_id` | string \| null | 气象站为 null |
| `location` | `{lon, lat}` | 点位 |
| `metric_codes` | string[] | 该设备上报的指标 |
| `status` | `online` \| `offline` \| `fault` | 指定时间点的状态 |
| `last_seen_at` | datetime | 最近一次上报 |
| `battery_pct` | int \| null | 电量 |
| `signal_rssi` | int \| null | 信号强度（dBm） |
| `data_source_id` | string | 来源 |

**`Metric`（扩展字段）**

| 字段 | 类型 | 说明 |
|---|---|---|
| `level` | `plot` \| `scenario` | 地块级或场景级（气象站） |
| `priority` | `core` \| `auxiliary` \| `secondary` \| `derived` | 见指标字典 |
| `frequency` | string | 原始频率，如 `1h`、`1d`、`5d` |
| `aggregation` | `mean` \| `sum` \| `last` | 按日聚合方式 |
| `stage_ranges` | `{stage_code: {min, max}}` \| null | 分生育期目标区间，`water_level` 必填 |

**`MetricObservation`（v2）**

| 字段 | 说明 |
|---|---|
| `id` | 唯一编号 |
| `plot_id` / `plot_code` | 场景级指标（气象站）为 null |
| `device_id` | 设备读数必填；人工调查可空 |
| `metric_code` | 必须在指标字典中 |
| `value` | 缺失时为 null |
| `unit` | 单位 |
| `observed_at` | 带时区时间（+08:00） |
| `batch_id` | 批次 |
| `data_source_id` | 来源 |
| `quality_flag` | `normal` \| `missing` \| `outlier` \| `drift` \| `error` |

**`DataQualityIssue`（扩展）**

`issue_type` 增加 `device_offline`、`drift`；增加 `device_id`、`started_at`、`ended_at` 以表达一段时间的问题。

**`GrowthStageRecord`**

| 字段 | 类型 | 说明 |
|---|---|---|
| `plot_id` | string | 地块 |
| `stage_code` | string | `recovering` 返青期、`tillering` 分蘖期、`jointing_booting` 拔节孕穗期、`heading_flowering` 抽穗扬花期、`grain_filling` 灌浆结实期、`maturity` 成熟期 |
| `stage_name` | string | 中文名 |
| `start_date` / `end_date` | date | 估计起止（当前阶段 `end_date` 可空） |
| `method` | `calendar` \| `gdd` \| `image` \| `manual` | 估计方法 |
| `gdd_at_start` | float \| null | 阶段起始时的有效积温 |
| `confidence` | float | 0 – 1 |
| `status` | `estimated` \| `confirmed` | Mock 阶段均为 `estimated` |

预计抽穗、成熟日期由生育期记录推算，替代原 `maturity_prediction` 指标。

**`FarmEvent`**

| 字段 | 类型 | 说明 |
|---|---|---|
| `event_id` | string | 编号 |
| `plot_id` | string \| null | 场景级事件为 null |
| `event_type` | string | `transplant` 插秧、`irrigation` 复水/灌水、`drainage` 排水、`mid_season_drying` 晒田、`deep_water_protection` 深水护胎、`fertilization` 追肥（只记录，不给用量建议）、`field_inspection` 巡查、`sensor_maintenance` 设备维护、`final_drainage` 断水落干 |
| `started_at` / `ended_at` | datetime | 起止 |
| `description` | string | 说明 |
| `data_source_id` | string | Mock 阶段为模拟农事记录 |

**`ReminderRule`**

| 字段 | 说明 |
|---|---|
| `rule_code` | 如 `W01` |
| `category` | `water` \| `environment` \| `growth_stage` \| `device` \| `data_quality` |
| `name` | 规则名称 |
| `applies_to_stages` | 适用生育期，空表示全季 |
| `condition` | 可读的触发条件描述 |
| `thresholds` | 默认阈值 |
| `default_level` | 默认级别 |
| `reference` | 依据说明 |

规则清单见 `docs/IMPORT_GUIDE.md`。

**`Reminder`**

| 字段 | 类型 | 说明 |
|---|---|---|
| `reminder_id` | string | 编号 |
| `scenario_id` | string | 场景 |
| `rule_code` | string | 触发规则 |
| `category` | string | 同规则 |
| `level` | `info` \| `attention` \| `warning` \| `critical` | 前端映射为 提示 / 关注 / 预警 / 严重 |
| `plot_id` / `device_id` | string \| null | 对象；场景级提醒 `plot_id` 为空 |
| `affected_plot_ids` | string[] | 受影响地块；地块级提醒即为自身 |
| `stage_code` | string \| null | 触发时所处生育期 |
| `metric_code` | string \| null | 相关指标 |
| `triggered_at` / `resolved_at` | datetime | 触发与解除时间；未解除为 null |
| `observed_value` / `threshold` | float / string | 触发值与阈值 |
| `title` | string | 如"A02 水位低于分蘖期下限" |
| `message` | string | 发生了什么 |
| `suggestion` | string | 提醒内容，结尾固定提示"需结合田间实际确认" |
| `evidence` | `{observation_ids, batch_id, data_source_id}` | 追溯依据 |

数据质量问题以 `category = data_quality` 的提醒对外呈现，`DataQualityIssue` 仍保留作为底层记录。

## PostGIS 说明

现有数据库表仍可短期使用历史表名：`import_batches` 作为 `ObservationBatch` 兼容表，`import_issues` 作为 `DataQualityIssue` 兼容表，`metric_observations.import_batch_id` 在 API 层映射为 `batch_id`。

阶段 B 接入真实传感器前，新增 `twin_scenarios`、`devices`、`data_sources`、`observation_batches`、`metric_observations`（时间精度到秒）、`growth_stage_records`、`farm_events`、`reminders`、`data_quality_issues` 等表，并编写迁移与回滚脚本。
