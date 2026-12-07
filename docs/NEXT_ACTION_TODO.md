# 下一步工作包

> 2026-11-06 纠偏后版本，取代 2026-05 的 10 项任务拆分和 2026-09 的"继续视觉重构"计划。背景见 `docs/REALIGNMENT_2026-11.md`，需求基线见 `docs/PROJECT_PLAN.md`。

## 执行原则

- **先数据，后页面。** 页面难看的根因是数据没有内容；WP1、WP2 不完成，前端改版没有意义。
- 每个工作包一个或几个提交，完成后更新 `docs/CHANGELOG.md`，运行对应验证再提交。
- 涉及 UI 的工作包必须做浏览器截图验收（1440×900、390×844），内置浏览器已可访问本地服务。
- 文档里写的字段、规则和阈值就是实施依据；实施中需要调整时，先改文档再改代码。

## 总览

| 顺序 | 工作包 | 优先级 | 依赖 | 主要产出 |
|---|---|---|---|---|
| WP0 | 文档纠偏 | P0 | — | ✅ 2026-11-06 完成 |
| WP1 | Mock 数据 v2 | P0 | WP0 | ✅ 2026-11-06 完成：新指标字典、地块迁至前郭灌区水田、气象 / 水位 / 长势 / 设备 / 生育期 / 农事生成、性格测试 |
| WP2 | 智能提醒规则引擎 | P0 | WP1 | ✅ 2026-11-06 完成：14 条规则、提醒与证据、回放口径（API 在 WP3） |
| WP3 | 后端 API v2 | P0 | WP1、WP2 | ✅ 2026-11-06 完成：扩展现有接口、新增设备 / 气象 / 生育期 / 时间轴 / 农事 / 提醒 / 趋势对比接口、前端类型 |
| WP4 | 视觉 token 与公共组件 | P0 | — | ✅ 2026-11-06 完成（`TargetBandChart` 并入 `services/overviewCharts.ts`） |
| WP5 | 地图层改造 | P0 | WP3、WP4 | ✅ 2026-11-06 完成（地图组件；地图孪生页接入在 WP7） |
| WP6 | 驾驶舱一屏化 + 时间轴回放 | P0 | WP5 | ✅ 2026-11-06 完成 |
| WP7 | 地图孪生页 | P0 | WP6 | ✅ 2026-11-06 完成（增量改造，保留原有异步行为测试） |
| WP8 | 地块画像 | P0 | WP3、WP4 | ✅ 2026-11-06 完成；水位图主宽度布局已在 2026-11-14 走查（U04）中完成 |
| WP9 | 指标对比与预警提醒页 | P0 | WP3、WP4 | ✅ 2026-11-06 完成（前端已不调用 `/api/analysis/warnings`，后端接口留 WP16 决定） |
| WP10 | 系统说明页 | P0 | WP3 | ✅ 2026-11-06 完成 |
| WP11 | 报告导出 | P0 | WP8 | ✅ 2026-11-14 完成（驾驶舱、地块画像导出报告；图表保存图片） |
| WP12 | 全站浏览器验收 + 文档回写 | P0 | WP6 – WP11 | ✅ 2026-12-07 完成；测试与构建通过，六页两种尺寸截图，用户手册、演示脚本、检查清单与文件导航已回写 |
| WP13 | 模拟实时模式 | P1 | WP3 | 演示时钟、轮询刷新 |
| WP14 | 情景推演（淹灌 vs 干湿交替） | P1 | WP1 | ✅ 2026-12-07 完成：单独页面，落干深度三档 |
| WP15 | 真实传感器接入方案 | P2 | — | 只写方案，等确认 |
| WP16 | 仓库清理 | 随时 | — | 合并过的 worktree / 分支、pytest 临时目录、推送 |

WP4 与 WP1 – WP3 可以并行。

## WP1 Mock 数据 v2（✅ 2026-11-06 完成）

完成情况：生成器在 `backend/app/services/mock/`，日聚合在 `backend/app/services/aggregation.py`；选址、参数与性格表现见 `docs/IMPORT_GUIDE.md`；`backend/tests/test_mock_data_v2.py` 断言 8 个地块性格、数据治理和确定性。现有接口改为返回日聚合值，前端做了最小兼容（`drift` 标记、默认指标、画像页字段取自 API）。地图仍按质量标记着色，留给 WP3 / WP5。

**目标**：生成一季像真田一样的 Mock 数据，每块地有可识别的性格。

**范围**：`backend/app/core/metric_dictionary.py`、`backend/app/schemas/data_model.py`、Mock 生成模块（替换 `services/demo_data.py`）、`backend/tests/`、相关文档。

**验收**：

- 指标字典与 `docs/METRIC_DICTIONARY.md` v2 一致，`maturity_prediction` 删除。
- 地块坐标在卫星底图上落在连片水田内（截图附在提交说明或 CHANGELOG 里描述），并记录到 `docs/IMPORT_GUIDE.md`。
- 测试断言 `docs/IMPORT_GUIDE.md` 中 8 个地块的性格都能被数据体现（例如 A02 孕穗期出现低于下限的小时读数、B03 生育期晚于 A01 4 天以上、A03 07-10 至 07-12 无读数）。
- 默认日期各地块 `water_level` 日均值至少呈现 3 档明显差异。
- `backend\.venv\Scripts\python.exe -m pytest backend\tests -q` 通过（旧测试按新数据调整，不删除数据治理类断言）。

**提示词**：

```text
请实施稻田智研平台工作包 WP1（Mock 数据 v2）。先读 AGENTS.md、docs/REALIGNMENT_2026-11.md、docs/PROJECT_PLAN.md、docs/METRIC_DICTIONARY.md、docs/DATA_MODEL.md、docs/IMPORT_GUIDE.md、docs/BACKEND_GUIDE.md，以及 backend/app/core/metric_dictionary.py、backend/app/schemas/data_model.py、backend/app/services/demo_data.py、backend/app/services/mvp_data.py 和 backend/tests。
按 IMPORT_GUIDE 的 v2 规则重写 Mock 生成：新指标字典、吉林中部水田坐标（在卫星底图上核验后写入配置）、寒地粳稻农时、小时级气象与水量平衡、长势与调查指标、设备、生育期记录、农事事件、注入的质量问题，固定随机种子并在启动时缓存。先写测试断言 8 个地块的性格，再实现。本工作包不做规则引擎和新 API（WP2、WP3），但要保证现有接口继续可用（按日聚合返回）。同步更新 DATA_MODEL、METRIC_DICTIONARY、IMPORT_GUIDE 中"当前实现"的描述和 CHANGELOG，运行后端测试后提交。
```

## WP2 智能提醒规则引擎（✅ 2026-11-06 完成）

完成情况：`backend/app/services/reminder_rules.py` + `reminders.py`，全季 33 条提醒；默认回放日期调整为 2025-07-22（活跃 4 条，覆盖水分、环境、生育期）；`backend/tests/test_reminders.py` 用合成读数覆盖水分规则命中 / 不命中，并校验证据可回查、文案边界与回放口径。A02 的慢复水改为只发生在 7 月渗漏期间。

**目标**：把读数变成可追溯的提醒。

**范围**：规则定义与阈值配置、规则执行服务、提醒模型、测试。

**验收**：

- 实现 `docs/IMPORT_GUIDE.md` 中 W01 – W04、E01 – E03、G01 – G02、D01 – D02、Q01 – Q03。
- 每条提醒包含规则编码、级别、生育期、触发值、阈值、触发与解除时间、证据（能在观测长表中找到）。
- 全季提醒数量与默认日期未解除数量落在 IMPORT_GUIDE"预期规模"区间。
- `suggestion` 结尾都是"需结合田间实际确认"，不含施肥量、用药等处方。

**提示词**：

```text
请实施稻田智研平台工作包 WP2（智能提醒规则引擎）。先读 AGENTS.md 的"智能提醒边界"、docs/IMPORT_GUIDE.md 的提醒规则、docs/DATA_MODEL.md 的 ReminderRule 和 Reminder。阈值集中配置，规则执行放独立 service，数据质量问题以 category=data_quality 的提醒呈现。先写测试：每条规则至少一个命中用例和一个不命中用例；证据可回查；默认日期 2025-07-20 未解除提醒 3–6 条且覆盖水分、环境、生育期三类。不新增依赖，不做 API（WP3）。同步文档与 CHANGELOG，运行后端测试后提交。
```

## WP3 后端 API v2（✅ 2026-11-06 完成）

完成情况：见 `docs/API.md`。现有接口增加回放日期、色阶填色与图例、生育期、小时粒度、水位目标带、坐标轴建议；新增 10 个接口；`frontend/src/types/api.ts` 已同步；`backend/tests/test_api_v2.py` 13 项。`/api/analysis/warnings` 仍保留，WP9 迁移后删除。

**目标**：按 `docs/API.md` 的"v2 规划"实现接口。

**验收**：

- 扩展 overview、metrics、plots、map/layers（连续色阶 `fill_color` 与 `legend`）、series（`granularity`、`target_band`）、metric-compare（`scale_hint`）。
- 新增 devices、weather/series、growth-stages、timeline、farm-events、reminders、reminders/rules、trend-compare。
- 每个新接口有 Pytest；`docs/API.md` 把已实现的接口从"规划"移到"当前已实现"。
- `/api/analysis/warnings` 暂时保留。
- 前端类型 `frontend/src/types/api.ts` 同步补充（页面暂不改）。

**提示词**：

```text
请实施稻田智研平台工作包 WP3（后端 API v2）。按 docs/API.md 的"v2 规划"实现，路由保持薄层，逻辑在 service。所有依赖日期的接口支持 date 参数以服务历史回放。地图 fill_color 按指标 color_scale 连续插值，质量标记只影响描边字段。每个接口写 Pytest，同步 frontend/src/types/api.ts 类型、docs/API.md 状态和 CHANGELOG。运行后端测试、npm --prefix frontend run build 后提交。
```

## WP4 视觉 token 与公共组件

**目标**：落实 `docs/DESIGN_SYSTEM.md` 的 v2 参数，补齐通用组件。

**验收**：

- `global.css`、`tailwind.config.js` 的圆角、阴影、稻穗金、水体蓝、文字颜色、字号与设计系统 v2 一致，并把设计系统"当前值"列同步。
- 新增 `ColorRampLegend`、`ScaleBar`（按相机高度计算）、`ReminderCard`、`TargetBandChart` 等组件，`utils/status.ts` 增加 `info` 与提醒级别映射。
- 六页截图确认整体风格变化且无布局破坏。

**提示词**：

```text
请实施稻田智研平台工作包 WP4（视觉 token 与公共组件）。读 docs/DESIGN_SYSTEM.md 的设计参数、状态与提醒级别、色阶、公共组件章节，修改 frontend/src/styles/global.css、tailwind.config.js、utils/status.ts 和 base 组件，新增设计系统列出的通用组件（先做不依赖新 API 的部分）。不新增 UI 库。运行前端测试与构建，用浏览器在 1440×900 和 390×844 截图六页核对，同步设计系统"当前值"与 CHANGELOG 后提交。
```

## WP5 地图层改造

**验收**：

- 地块按色阶填色，质量问题只改描边；图例为渐变条。
- 设备点位、提醒高亮、图层开关面板、比例尺与坐标、底图失败浅色兜底。
- 页面切到后台再回来不黑屏。
- 截图核对地块在水田上、默认日期至少 3 种颜色。

**提示词**：

```text
请实施稻田智研平台工作包 WP5（地图层改造）。读 docs/DESIGN_SYSTEM.md 的"地图规范"和 docs/API.md 的 map/layers、devices、reminders。改造 frontend/src/components/base/CesiumMapPanel.vue 及相关 services：色阶填色、描边表达质量、设备点、提醒高亮（尊重减少动态效果）、图层面板、按相机计算的比例尺、底图失败兜底、页面重新可见时重绘。为色阶插值等纯函数补测试。运行 test:map、test:map-page 和构建，浏览器截图核对后提交。
```

## WP6 驾驶舱一屏化 + 时间轴回放

**验收**：

- 1440×900 下驾驶舱无页面滚动，布局符合设计系统示意。
- 回放 store 驱动地图、Inspector、趋势和提醒同步刷新，过期响应被丢弃。
- 时间轴显示生育期色带、农事事件、提醒密度、游标、播放与倍速。
- 默认选中有提醒的地块，Inspector 不出现空态。

**提示词**：

```text
请实施稻田智研平台工作包 WP6（驾驶舱一屏化 + 时间轴回放）。读 docs/DESIGN_SYSTEM.md 的"场景驾驶舱"和"时间轴与回放"、docs/FRONTEND_GUIDE.md。新增 Pinia 回放 store、GrowthStageTimeline、PlaybackControl、PlotListRail、PlotInspector，重写 OverviewPage.vue。回放联动逻辑放 services 并补测试（节流、过期响应、事件合并）。运行前端测试和构建，浏览器截图（含播放过程中的两帧）核对后提交，并更新 USER_MANUAL 驾驶舱部分与 CHANGELOG。
```

## WP7 地图孪生页

**提示词**：

```text
请实施稻田智研平台工作包 WP7（地图孪生页）。按 docs/DESIGN_SYSTEM.md 的"地图孪生"重排 MapAnalysisPage.vue：工具带、约 640px 地图、图层面板、回放条、共用 Inspector、默认选中、下方多指标趋势与设备状态。保留 ?plotId 定位与现有 test:map-page 覆盖的异步行为，按需更新测试。运行前端测试和构建，浏览器截图核对后提交，更新 USER_MANUAL 与 CHANGELOG。
```

## WP8 地块画像

**提示词**：

```text
请实施稻田智研平台工作包 WP8（地块画像）。删除 PlotDetailPage.vue 中写死的面积、品种和日期，改读 API。按 docs/DESIGN_SYSTEM.md 的"地块画像"重排：身份栏、生育进度（积温曲线 + 阶段分段 + 预计抽穗 / 成熟）、水位目标带主图与事件标记、环境小图、长势与调查、化验表、提醒历史、农事事件、批次来源。运行前端测试和构建，浏览器截图核对后提交，更新 USER_MANUAL 与 CHANGELOG。
```

## WP9 指标对比与预警提醒页（✅ 2026-11-06 完成）

完成情况：指标对比页以多地块趋势叠加为主图（日 / 小时粒度），排行图支持"数值（scale_hint 缩放）/ 与均值差"，新增区域对比与指标说明；预警分析页改名"预警提醒"，五类统计、当日活跃 / 全季、三栏（列表 / 地图 / 详情证据图带阈值线）与明细表，数据来自 `/api/reminders`。前端删除 `fetchWarnings`、`WarningsResponse` 与只剩测试使用的 `services/twinAnalysis.ts`（及 `test:twin-analysis`）。新增 `test:compare-view`、`test:reminder-view`。

**提示词**：

```text
请实施稻田智研平台工作包 WP9。指标对比页：多地块趋势叠加为主图，排行图使用 scale_hint 或"与均值差值"视图，粒度可选。预警分析页改名"预警提醒"：类别统计带、筛选、三栏（列表 / 地图 / 详情含证据小图与阈值线）、明细表，数据改用 /api/reminders；迁移完成后删除前端对 /api/analysis/warnings 的依赖并在 docs/API.md 标注。运行前端测试和构建，浏览器截图核对后提交，更新 USER_MANUAL 与 CHANGELOG。
```

## WP10 系统说明页（✅ 2026-11-06 完成）

完成情况：五层架构表（阶段 A / B 对照）、四层孪生、数据阶段 A / B / C 与当前模式、系统边界、提醒规则表、指标字典、设备清单（均来自 API）、文档索引；红绿渐变边界卡已去掉。

**提示词**：

```text
请实施稻田智研平台工作包 WP10（系统说明页）。按 docs/DESIGN_SYSTEM.md 重写 SystemDocsPage.vue：五层架构图、四层孪生、数据阶段 A/B/C 与当前模式、设备清单、提醒规则表、指标字典（都来自 API）、文档索引。去掉红绿渐变边界卡。运行构建与浏览器截图核对后提交，更新 USER_MANUAL 与 CHANGELOG。
```

## WP11 报告导出（✅ 2026-11-14 完成）

完成情况：驾驶舱与地块画像增加"导出报告"（浏览器打印，A4 横向，可另存为 PDF），打印页眉含场景、日期、地块、数据模式、导出时间和"模拟数据"标注；打印版式通过 `html.rf-print` 在打印前按纸张宽度排版，图表同步重绘、地图转为快照；带 `saveName` 的图表可保存 2 倍像素 PNG。新增 `services/reportExport.ts`（`test:report-export`）、`utils/printReport.ts`、`ReportHeader`、`ReportExportButton`。未新增依赖。用无头 Edge 按打印媒体导出 PDF 核对两页版式。

**提示词**：

```text
请实施稻田智研平台工作包 WP11（报告导出）。在地块画像和驾驶舱增加"导出报告"：打印样式表 + window.print()，隐藏导航与控件，页眉写场景、日期、数据模式与"模拟数据"标注；图表增加 ECharts 保存图片。不新增依赖。浏览器中实际打印预览核对后提交，更新 USER_MANUAL 与 CHANGELOG。
```

## WP12 全站验收与文档回写

运行全部后端与前端测试、构建；六页两种尺寸截图；按实际画面重写 `docs/USER_MANUAL.md`，校对 `docs/DEMO_SCRIPT.md`，更新 `docs/RELEASE_CHECKLIST.md` 与 `docs/PROJECT_INVENTORY.md`。

2026-11-14 走查发现的 20 条界面问题（U01 – U20）与 UI 改进思路见 `docs/UI_REVIEW_2026-11-14.md`。20 条问题与改进思路 A – G（含沉浸式驾驶舱）已于 2026-11-14 全部落地。

**完成记录（2026-12-07）**：后端 73 项、前端 13 组测试与构建通过；六页在 1440×900 与 390×844 下截图，无页面级横向滚动与错误态。验收中修复手机端三处排版（地图比例尺压住图例、画像水位标题被区间切换挤压、系统说明规则表触发条件列过窄）和提醒详情数据来源重复显示批次号。`USER_MANUAL.md` 按实际画面重写，`DEMO_SCRIPT.md` 按当前 Mock 数据逐句校对，`RELEASE_CHECKLIST.md` 增加核对结果列，`PROJECT_INVENTORY.md` 更新到当前状态。

## WP13 模拟实时模式（P1）

后端演示时钟按设定倍速推进，`/api/realtime/latest` 返回新读数；前端开关进入实时模式后轮询刷新驾驶舱。为阶段 B 真实上报保留同一前端路径。

## WP14 情景推演（P1，✅ 2026-12-07 完成）

在同一 Mock 气象下分别模拟"常规淹灌"和"干湿交替"两种管理，比较全季灌水量、灌水次数、水位过程；结果在系统说明或单独面板展示，可作为毕设的量化实验。实施前先确认展示位置。

**完成记录（2026-12-07）**：用户确认三点——单独页面（侧栏"情景推演"）、策略按默认值定义、干湿交替落干深度提供 −10 / −15 / −20 cm 三档。后端 `services/irrigation_scenarios.py` 与 `GET /api/analysis/irrigation-scenarios`，前端 `IrrigationScenarioPage.vue` 与 `services/scenarioView.ts`。默认 −15 cm 全场节水 24.3%，−20 cm 节水 30.2% 但敏感期出现 978 小时根层缺水，−10 cm 只节水 4.3%。规则与结果表见 `docs/IMPORT_GUIDE.md`"情景推演"。

## WP15 真实传感器接入方案（P2，只写方案）

需要用户提供：传感器型号与测量项、主控板、上报协议与间隔、安装位置与坐标、供电与网络条件。方案应覆盖：MQTT 与 HTTP 取舍、设备注册、数据校准记录、断线缓存与补传、Mock 与真实切换、PostGIS 表结构与迁移。写成文档等待确认，不写代码。

## WP16 仓库清理

- `.worktrees/push-latest-safe`、`.worktrees/tailwind-shadcn-vue-migration` 对应分支已通过 PR 合并，可移除 worktree。
- `backup/*` 两个分支确认无用后删除。
- `git worktree list` 中停在 `30ae605`（detached HEAD）的 Codex 本机 worktree 有一处未提交的 `README.md` 改动，先看内容再决定是否移除。
- `backend/` 下多个 pytest 临时目录有权限问题，清理并在 `.gitignore` 中统一忽略。
- `main` 领先 `origin/main` 的提交，经用户授权后推送。
