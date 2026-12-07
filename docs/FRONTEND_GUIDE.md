# 前端开发指南

> 2026-11-06 纠偏版。目标布局与视觉规范见 `docs/DESIGN_SYSTEM.md`，接口见 `docs/API.md`，实施顺序见 `docs/NEXT_ACTION_TODO.md`。

## 技术基线

Vue 3、TypeScript、Vite、Vue Router、Pinia、Tailwind CSS、shadcn-vue / Reka UI、lucide-vue-next、Axios、ECharts、CesiumJS。Ant Design Vue 已移除，不再迁移技术栈，不新增 UI 库。

## 入口与组件边界

`main.ts → App.vue → router/index.ts → MainLayout.vue → base/AppShell.vue → pages/*`。

- `components/ui`：shadcn-vue 交互原子源码组件。
- `components/base`：布局、标题、状态、筛选、图表、表格、地图。
- `components/workbench`：地图页使用的 CommandBar、DataPanel、InspectorPanel、MetricValue、StatusBadge、TwinMapPanel；AppShell、AppSidebar 为兼容转发。
- `components/map`：已有趋势组件，按引用维护。
- `api`、`types`：HTTP 与标准化数据类型，字段与 `docs/API.md` 保持一致。
- `services`：可独立测试的转换、聚合、联动规则。
- `composables`：地图状态等组合逻辑。
- `stores`（v2 新增）：回放状态（当前日期、播放中、速度）和当前选中地块，供驾驶舱、地图页、Inspector、时间轴共享。
- `styles/global.css`：全站 CSS 变量，页面不复制冲突规范。

新增或移动目录前按 AGENTS 规则确认；`stores/` 已在本次纠偏中确认。

## 页面入口

| 路由 | 文件 | v2 页面名 |
|---|---|---|
| /overview | OverviewPage.vue | 场景驾驶舱 |
| /map-twin | MapAnalysisPage.vue | 地图孪生 |
| /plot-detail/:plotId? | PlotDetailPage.vue | 地块画像 |
| /metric-compare | MetricComparePage.vue | 指标对比 |
| /warnings | WarningAnalysisPage.vue | 预警提醒 |
| /irrigation-scenarios | IrrigationScenarioPage.vue | 情景推演（WP14） |
| /system-docs | SystemDocsPage.vue | 系统说明 |

页面导航使用 `services/pageLinkage.ts`。

## 必须遵守

- 不写死业务数值。WP1 已把 `PlotDetailPage.vue` 的面积、品种、插秧日期改为读取 API，并删除写死的播种、成熟、创建时间；预计抽穗 / 成熟日期在 WP8 接入生育期接口后展示。
- 需求要求的展示（气象、水位、设备、生育期、农事、提醒）如果 API 还没有，先做后端，不删展示、不写死占位。
- 回放日期统一来自 store；任何依赖日期的请求都要能丢弃过期响应。
- 地图色阶、图例、比例尺按 `docs/DESIGN_SYSTEM.md` 实现；`fill_color` 以后端为准，前端只在后端缺省时用同一色阶兜底。
- Cesium 容器保持稳定高度与 ResizeObserver；页面隐藏后重新显示时要触发一次重绘，避免黑屏。
- 打印版式写在 `html.rf-print` 选择器下（scoped 样式直接写 `html.rf-print .xxx`，不要用 `:global()`），不要只写在 `@media print` 里；只在纸张设置、`break-*` 这类纯打印属性上用 `@media print`。不需要打印的控件加 `no-print`，只在打印时出现的内容用 `print-only` / `print-only-inline`。新组件若需在打印前重排或截图，用 `utils/printReport.ts` 的 `onPrintModeChange` / `registerPrintPreparer`。

## 当前实现状态（2026-11-14）

- 六页均可打开，API 联动、过期响应处理、地图选择同步已有测试覆盖（`test:map-page` 等）。
- WP14 情景推演（2026-12-07）：新增 `IrrigationScenarioPage.vue`，图表与汇总在 `services/scenarioView.ts`（`test:scenario-view`），接口 `api/twin.ts` 的 `fetchIrrigationScenarios`；页面不跟随顶栏日期。水位图的时间缩放只响应 Ctrl + 滚轮，普通滚轮留给页面滚动。
- 页面评估修正（2026-12-07）：地图孪生新增着色方式（`services/mapColorModes.ts`：数值 / 相对目标 / 较前一天 / 较 7 天前，`test:map-color-modes`）；水位目标带堆叠改用 `stackStrategy: 'all'`，下限为负时不再画到 0 以上；`utils/labels.ts` 新增 `frequencyLabel` / `aggregationLabel`。
- 第二轮界面优化（2026-11-14）：`base/GlobalStatusBar.vue` 顶栏全局状态条（负责初始化季节与默认日期，页面不再放日期控件）；`utils/chartTheme.ts` 全站 ECharts 主题（`EChartView` 以 `CHART_THEME` 初始化）；`utils/labels.ts` 数据来源中文名；`overviewCharts.buildMetricLineOption` 通用单指标折线；`compareView.targetDeviations / mostOffTarget` 偏离目标排行；`mapAnalysis.targetStatus` 相对目标状态；`CesiumMapPanel` 新增 `hoverPlotId` 属性与 `plot-hover` 事件、底图降饱和、填充色渐变；`PlotListRail` 新增 `hoverPlotId` 与 `hover` 事件。设计参数见 `DESIGN_SYSTEM.md`"2026-11-14 视觉调整"。
- 界面走查修复（2026-11-14，见 `docs/UI_REVIEW_2026-11-14.md`）：`PlotInspector` 为驾驶舱与地图孪生共用的地块详情（新增 `maxReminders`）；`StatusTag` 新增 `quiet`（正常不打彩色标签）；画像页逻辑在 `services/plotProfileView.ts`（`test:plot-profile-view`）；`CesiumMapPanel` 初始取景改为按 `collectLonLatPoints` 算包围球同步设置相机，不再依赖 `viewer.zoomTo(dataSource)`；`overviewCharts` 的参考线每条自带标签，当前日期竖线不显示文字。
- WP11（2026-11-14）：驾驶舱、地块画像的"导出报告"（`ReportExportButton` → `printReport`）与打印页眉（`ReportHeader`）；`EChartView` 新增 `saveName` 属性（保存图片按钮），进入 / 退出打印模式时无动画重绘；`CesiumMapPanel` 打印时以画布快照代替 WebGL 画布；`main.ts` 调用 `installPrintMode()` 让 Ctrl+P 也进入打印模式。文件名与页眉字段在 `services/reportExport.ts`（`test:report-export`）。
- WP9、WP10（2026-11-06）：指标对比页以多地块趋势叠加为主图（日 / 小时粒度、时间轴取各地块并集），排行图支持"数值 / 与均值差"，逻辑在 `services/compareView.ts`；预警分析页改名"预警提醒"，数据改用 `/api/reminders`、`/api/reminders/{id}`，类别统计、排序、阈值解析和证据图在 `services/reminderView.ts`；系统说明页的规则表、指标字典、设备清单全部来自 API。前端已删除 `fetchWarnings`、`WarningsResponse` 类型和只剩测试在用的 `services/twinAnalysis.ts`。
- WP7、WP8（2026-11-06）：地图孪生页与回放 store 双向同步日期、共享选中地块，接入设备与图例（`test:map-page` 增至 14 项，测试替身补充 `@/api/twin`、`@/stores/playback`）；地块画像按回放日期加载摘要、提醒与农事，新增 `services/plotProfileCharts.ts` 与 `overviewCharts.buildWaterManagementOption`。注意：services 之间不要互相 import（Node 测试需要 `.ts` 后缀而 Vite 不允许），共享常量用测试保证一致。
- WP4 – WP6（2026-11-06）：视觉参数落地；`CesiumMapPanel` 支持 `devices`、`legend`、`legendTitle`、`valueUnit` 属性和内置图层面板 / 比例尺；新增 `stores/playback.ts`（回放日期、播放、倍速、选中地块）、`api/twin.ts`、`services/playback.ts`、`services/overviewCharts.ts`、`services/colorRamp.ts`、`services/mapOverlays.ts`；`components/workbench` 新增 `GrowthStageTimeline`、`PlotListRail`、`PlotInspector`，`components/base` 新增 `ColorRampLegend`、`ReminderCard`。驾驶舱已按设计系统一屏化：数据按"已加载完成的日期"统一展示，播放时请求序号丢弃过期响应。
- WP1 后：默认指标为田面水位、默认日期 2025-07-22（WP2 由 07-20 调整）；质量标记 `drift` 按"预警"显示；预警页去掉按指标编码臆测的文案，改为按缺失 / 突变 / 漂移描述；画像页指标快照按 v2 字典排序。
- 纠偏前（2026-11-05）与 v2 的主要差距：无回放 store、无时间轴、无设备与提醒展示、地图按质量着色、驾驶舱需滚动、地图页默认无选中。以上已在 WP4 – WP10 中补齐；剩余见 `docs/NEXT_ACTION_TODO.md` 的 WP11 起。
- 2026-11-05 浏览器实测截图问题见 `docs/REALIGNMENT_2026-11.md`。

## 测试与验收

```powershell
npm --prefix frontend run test:overview
npm --prefix frontend run test:page-linkage
npm --prefix frontend run test:map
npm --prefix frontend run test:map-page
npm --prefix frontend run test:color-ramp
npm --prefix frontend run test:map-overlays
npm --prefix frontend run test:map-color-modes
npm --prefix frontend run test:scenario-view
npm --prefix frontend run test:playback
npm --prefix frontend run test:overview-charts
npm --prefix frontend run test:plot-profile-charts
npm --prefix frontend run test:plot-profile-view
npm --prefix frontend run test:compare-view
npm --prefix frontend run test:reminder-view
npm --prefix frontend run test:report-export
npm --prefix frontend run build
```

除 `test:map-page`（用 Vue SFC 编译器执行真实页面 setup 检查异步状态）外都是 Node 服务测试，都不是浏览器 E2E。新增逻辑（色阶插值、回放节流、时间轴事件合并、提醒排序、趋势对比）应放在 `services/` 中并补对应测试。

浏览器验收：2026-11-05 已确认 Claude 内置浏览器可以访问本地 5173 / 8000。每轮 UI 改动后在 1440×900 与 390×844 下截图六页；截图保存在仓库外。Cesium 首帧加载较慢，截图前等待底图与地块绘制完成；页面在后台标签时地图可能暂停渲染，以前台截图为准。
