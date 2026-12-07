# 指标字典

> 2026-11-06 纠偏：指标体系从"土壤养分为主"改为"水分管理与生育期为主"。下面先列 v2 目标字典（按此实施），再列当前代码中的指标及其去向。

## 规则

- 所有观测必须引用指标编码；新增指标必须同步更新后端 `core/metric_dictionary.py`、`docs/API.md`、`docs/DATA_MODEL.md` 和本文件。
- 地图按指标的连续色阶着色（`color_scale`），质量标记只改变描边和图例，不再决定填充色。
- 演示正常范围和阶段目标是 **Mock 演示默认值**，用于生成数据和触发提醒；用于真实田块前需与导师或当地农技规范核对。
- 原始读数保持长表；按日聚合由 API 完成，聚合方式由 `aggregation` 决定。
- 时区统一 Asia/Shanghai（+08:00）。

## v2 目标字典

### 核心指标（P0，驾驶舱和地图默认可选）

| 编码 | 名称 | 层级 | 单位 | 原始频率 | 日聚合 | 色阶 | 演示正常范围 | 来源（阶段 A → B） |
|---|---|---|---|---|---|---|---|---|
| `water_level` | 田面水位 | 地块 | cm（相对田面：正值为水层深度，负值为田面以下） | 1 h | 均值，附最小/最大 | `dry-wet`（棕 → 浅 → 蓝） | 随生育期变化，见 `docs/IMPORT_GUIDE.md` 阶段目标表 | Mock 田间节点 → 水位传感器 |
| `water_temperature` | 田面水温 | 地块 | °C | 1 h | 均值，附最小/最大 | `cool-warm` | 18 – 32 | Mock 田间节点 → 水温探头 |
| `soil_temperature` | 土壤温度（5 cm） | 地块 | °C | 1 h | 均值 | `cool-warm` | 15 – 30 | Mock 田间节点 → 土温探头 |
| `air_temperature` | 气温 | 场景（气象站） | °C | 1 h | 均值，附最低/最高 | `cool-warm` | 低温/高温阈值见提醒规则 | Mock 气象站 → 温湿度传感器 |
| `air_humidity` | 空气相对湿度 | 场景（气象站） | % | 1 h | 均值 | `dry-wet` | 50 – 95 | Mock 气象站 → 温湿度传感器 |
| `rainfall` | 降水量 | 场景（气象站） | mm | 1 h（小时累计） | 求和 | `rain`（白 → 蓝） | — | Mock 气象站 → 雨量计 |
| `crop_growth` | 长势指数 | 地块 | 指数（0 – 1） | 1 d | 当日值 | `red-yellow-green` | 随生育期上升，抽穗前后达峰 | Mock 调查 → 阶段 C 可由图像计算 |

默认地图指标：`water_level`。

`water_level` 的读数合理范围（`normal_range`）为 −30 ~ 25 cm：观测管最深约 −30 cm，深水护胎可到 20 cm 以上。它只表示读数是否可信，农艺上看分阶段目标。

### 辅助指标（P0，画像与对比页使用，不参与默认地图）

| 编码 | 名称 | 层级 | 单位 | 原始频率 | 色阶 | 演示正常范围 | 说明 |
|---|---|---|---|---|---|---|---|
| `soil_moisture` | 土壤体积含水率 | 地块 | % | 1 h | `dry-wet` | 30 – 55 | 淹水期接近饱和（约 51%），只在晒田、落干期有判读意义；真实探头需本地校准 |
| `plant_height` | 株高 | 地块 | cm | 5 d（人工调查） | `red-yellow-green` | 随生育期 | 保留 |
| `leaf_area_index` | 叶面积指数 | 地块 | LAI | 5 d（人工调查） | `red-yellow-green` | 随生育期 | 保留 |
| `chlorophyll` | 叶绿素 | 地块 | SPAD | 5 d（人工调查） | `red-yellow-green` | 30 – 50 | 保留 |

### 派生指标

| 编码 | 名称 | 单位 | 计算方式 | 用途 |
|---|---|---|---|---|
| `accumulated_temperature` | 有效积温 | °C·d | 自插秧日起累加 max(日均气温 − 10, 0) | 生育期估计的依据，画像页与时间轴展示 |

### 次要指标（化验类，低频）

| 编码 | 名称 | 单位 | 频率 | 说明 |
|---|---|---|---|---|
| `nitrogen` | 碱解氮 | mg/kg | 每季 3 次（06-05、07-10、08-20） | 降级保留；不参与提醒、不作默认地图指标 |
| `phosphorus` | 有效磷 | mg/kg | 同上 | 同上 |
| `potassium` | 速效钾 | mg/kg | 同上 | 同上 |
| `ph` | pH | pH | 同上 | 同上 |
| `organic_matter` | 有机质 | g/kg | 同上 | 同上 |
| `soluble_total_salt` | 可溶性总盐分 | g/kg | 同上 | 同上 |

依据：研究报告指出低成本在线 NPK 探头精度和稳定性不足，适合看大致趋势，不适合作为核心决策变量；建议改为"人工化验值周期录入 + 平台关联分析"。

### 删除

| 编码 | 原因 |
|---|---|
| `maturity_prediction` | 由生育期记录中的"预计成熟日期"取代（见 `docs/DATA_MODEL.md` 的 `GrowthStageRecord`） |

## 实现状态

2026-11-06 WP1 已按上表实现：`backend/app/core/metric_dictionary.py` 共 18 个指标，每个指标带 `level`、`priority`、`frequency`、`aggregation`，`water_level` 带分生育期目标 `stage_ranges`（另含插秧前与晒田目标）；`DEFAULT_METRIC_CODE = "water_level"`；`maturity_prediction` 已删除，前端引用同步移除。

WP3 已实现地图按 `color_scale` 连续着色（后端 `services/color_scale.py` 计算 `fill_color` 与图例色标）；前端渐变图例与描边表达质量标记在 WP5 完成。
