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

2026-09-06 修复目标：地图重新查询后以新图层属性刷新同一选中地块；搜索或区域筛选排除选中地块时清空详情及路由选择；清除选择、查询失败和页面卸载后丢弃过期详情响应并结束加载。数据字段和 API 契约不变，继续使用地图图层、地块摘要与时序接口；页面结构不变，详情来源与批次取所选日地图属性，底部指标表明确为最新快照。移除未随相机缩放计算的固定比例尺。

`MapAnalysisPage` 使用现有查询、路由与趋势接口，筛选位于画布上方的工具带。图层组件负责地块绘制、选择反馈、透明度、定位和缩放。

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
npm --prefix frontend run test:map-page
npm --prefix frontend run build
```

前四组为 Node 服务测试，`test:map-page` 通过 Vue SFC 编译器执行真实页面 setup 和 Vue watcher，并用受控 API Promise、路由替身检查异步状态。均不是真实浏览器 E2E。页面回归覆盖指标/日期刷新、搜索、区域、清除、失败、过期响应、卸载和跨页 URL 选择。

视觉验收应覆盖 1440×1000、390×844，以及首页/地图当前筛选、空状态、长 ID、移动导航和跨页跳转。目前内置浏览器因管理员策略校验不可用而未完成，不得标为已通过。构建保留 Cesium 大 chunk 与 VueUse PURE 提示。

## 自动化截图操作

前提：浏览器管理员策略校验恢复并允许访问本地开发站点，前后端分别已在 5173/8000 启动。当前错误是浏览器工具无法验证管理员策略，现有信息不能确定应修改哪项宿主配置；不能把切换浏览器、终端 CLI 或地址转发用作绕过方式。下列命令仅供访问限制解决后使用，本次未执行。

已有 Node/npm/npx，无需将截图工具加入项目业务依赖。在仓库外的临时目录运行，避免提交会话缓存和截图。命令参考 [Playwright CLI 官方文档](https://playwright.dev/docs/getting-started-cli) 和 [截图参数](https://playwright.dev/agent-cli/commands/screenshots-pdf)。

```powershell
$captureDir = Join-Path $env:TEMP ('ricefield-capture-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $captureDir | Out-Null
Set-Location -LiteralPath $captureDir
npx --yes --package @playwright/cli playwright-cli -s=ricefield open http://127.0.0.1:5173/map-twin
npx --yes --package @playwright/cli playwright-cli -s=ricefield run-code 'async (page) => { await page.setViewportSize({ width: 1440, height: 1000 }); }'
npx --yes --package @playwright/cli playwright-cli -s=ricefield snapshot
# 确认快照中加载已结束、真实地图和图表已绘制，再留存截图。
npx --yes --package @playwright/cli playwright-cli -s=ricefield screenshot --full-page --filename=map-twin-desktop.png
npx --yes --package @playwright/cli playwright-cli -s=ricefield run-code 'async (page) => { await page.setViewportSize({ width: 390, height: 844 }); }'
npx --yes --package @playwright/cli playwright-cli -s=ricefield screenshot --full-page --filename=map-twin-mobile.png
npx --yes --package @playwright/cli playwright-cli -s=ricefield close
```

依次使用 `goto` 打开 `/overview`、`/map-twin`、`/plot-detail`、`/metric-compare`、`/warnings`、`/system-docs`，每页按上面的两种尺寸截图。初始截图之外，还要留存选择地块、切换指标/日期、搜索无结果、清除选择和手机导航展开状态。快照用于读取控件，PNG 用于检查地图与图表视觉；出现加载或底图错误时保留错误证据，不记作正常页面验收通过。
