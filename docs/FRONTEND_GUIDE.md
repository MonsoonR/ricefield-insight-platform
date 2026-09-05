# 前端开发指南

## 当前基线

Vue 3、TypeScript、Vite、Vue Router、Pinia、Tailwind CSS、shadcn-vue / Reka UI、lucide-vue-next、Axios、ECharts、CesiumJS。Ant Design Vue 已移除，无需重做技术栈迁移。

当前工作是继续完成六页视觉重构。设计参数见 `docs/DESIGN_SYSTEM.md`，项目文件用途和历史资产见 `docs/PROJECT_INVENTORY.md`。

## 入口与组件边界

`main.ts → App.vue → router/index.ts → MainLayout.vue → base/AppShell.vue → pages/*`。

- `components/ui`：已生成的交互原子源码组件，不重新安装另一套 UI 库。
- `components/base`：布局、标题、状态、筛选、图表、表格、地图。
- `components/workbench`：地图页实际使用的 CommandBar、DataPanel、InspectorPanel、MetricValue、StatusBadge、TwinMapPanel。AppShell、AppSidebar 为兼容转发。
- `components/map`：已有趋势组件，按引用维护。
- `api`、`types`：HTTP 与标准化数据类型。
- `services`：可独立测试的转换、聚合、查询计划与联动规则。
- `composables`：已有地图状态组合逻辑。
- `styles/global.css`：全站 CSS 变量，禁止页面复制一套冲突规范。

不因某组件当前首页不用就整目录删除。新增/移动目录仍需按 AGENTS 规则确认。

## 页面入口

| 路由 | 实现 |
|---|---|
| /overview | OverviewPage.vue |
| /map-twin | MapAnalysisPage.vue |
| /plot-detail/:plotId? | PlotDetailPage.vue |
| /metric-compare | MetricComparePage.vue |
| /warnings | WarningAnalysisPage.vue |
| /system-docs | SystemDocsPage.vue |

六页保持标准 API 消费，不解析原始 Excel/GeoJSON/PDF/图片。页面导航使用 `services/pageLinkage.ts`。

## 首页实现

- 通过场景、指标、日期和预警 API 初始化，再查询地图；统计带明确是完整场景范围。
- 指标、日期、区域切换自动刷新图层，刷新按钮可重试；搜索按地块编号/名称匹配。
- 切换区域或搜索后，选择仍可见的原地块，否则选择首个可见地块；空图层清空详情。
- 点击地图/地块按钮更新当前值、来源、批次、时序和地块质量预警。
- 当前值来自所选日地图属性，不用 latest_observations 冒充历史日期观测。
- 时序请求带 endDate，并通过 `buildOverviewTrend` 再次裁剪，显示近 7/15/30 次观测；缺失为 null，不转换为 0。
- 请求序号屏蔽过期响应；组件卸载后不写入状态。初始化失败提供重新加载。
- 首页不显示虚构的传感器、不可操作的图层开关、未接入指标卡片或固定农事记录。

## 地图页实现

`MapAnalysisPage` 保留原查询、选中、路由与趋势逻辑，本轮将筛选从 Cesium filters slot 移到画布上方的工具带。图层组件负责地块绘制、选择反馈、透明度、定位和缩放。

从其他页面进入 `/map-twin?plotId=...` 时按路由定位。用户在工具带可刷新、搜索、定位首个地块、清除选择。右侧详情、下方趋势及指标表继续使用现有接口；指标表标题和说明应明确最新快照口径。

Cesium 需稳定容器高度和 ResizeObserver，保留 resize 同步逻辑。不得为视觉替换地图内核或把生成图当运行地图。

## 其余页面

- 画像：保留地块摘要、指标快照、时间范围切换、观测批次和地图定位；只统一版式和字体。
- 对比：保留排名、区域统计、状态分布、明细、较昨日变化及点击跳转；五项 KPI 改为统计带。
- 预警：保留类型/等级筛选、地图定位、列表和明细高亮；类型命名仍沿用现有规则，不代表新增趋势模型。
- 说明：保留模拟场景说明、功能边界、文档索引与 Sheet，移除装饰场景背景。

## 测试与验收

```powershell
npm --prefix frontend run test:overview
npm --prefix frontend run test:page-linkage
npm --prefix frontend run test:twin-analysis
npm --prefix frontend run test:map
npm --prefix frontend run build
```

上述四组为 Node 服务测试，不是真实浏览器 E2E。本轮新增历史日期、缺失点、零值、区域切换与空图层回退测试。

视觉验收应覆盖 1440×1000、390×844，以及首页/地图当前筛选、空状态、长 ID、移动导航和跨页跳转。目前内置浏览器因管理员策略校验不可用而未完成，不得标为已通过。构建保留 Cesium 大 chunk 与 VueUse PURE 提示。
