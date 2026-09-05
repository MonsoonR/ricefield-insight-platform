# 项目文件与重构现状

核对日期：2026-09-05。用途：知道现有成果放在哪里、哪些代码正在生效，以及页面效果重构还缺什么。此文件记录事实，不扩大 MVP 或替代接口契约。

## 当前结论

- Vue 3 + Tailwind CSS + shadcn-vue / Reka UI 已落地，Ant Design Vue 已退出运行时与依赖树。继续做页面设计和组件统一，不需要再次迁移框架。
- 六页路由、FastAPI 查询服务、模拟场景及测试已存在。默认数据是 8 个地块、11 个指标、45 天观测与 6 条质量预警。
- 本轮重做首页，统一六页框架与公共组件。代码完成不等于视觉验收完成：本地浏览器受管理员策略校验阻止，当前截图、桌面/窄屏交互检查仍待完成。
- 本次开始时当前分支为 `main`，工作区干净，HEAD 为 `73d164a`；相对本地远端跟踪记录领先 1 个提交。这是核对快照，未来任务仍应现场查看 Git 状态。

## 文件导航

| 位置 | 现有内容 | 后续怎么用 |
|---|---|---|
| `frontend/src/main.ts`、`App.vue`、`router/index.ts` | 前端挂载与六页路由 | 应用入口；不在这里堆业务逻辑 |
| `frontend/src/layouts/MainLayout.vue` | 使用 `base/AppShell` 承载路由 | 全局布局唯一入口 |
| `frontend/src/components/base/` | 主布局、导航、筛选、状态、表格、图表、Cesium | 改全站视觉优先改这一层 |
| `frontend/src/components/ui/` | shadcn-vue / Reka UI 原子源码组件 | 保留选择器、抽屉、按钮的交互与无障碍能力 |
| `frontend/src/components/workbench/` | 命令栏、地图容器、对象详情、数值与状态 | 部分仍在地图页使用；不得整目录当垃圾删除 |
| `frontend/src/components/map/` | 地块趋势组件 | 检查引用后维护，不能仅因当前首页不用就删除 |
| `frontend/src/pages/` | 六页业务组件 | 页面组合和交互；见下表 |
| `frontend/src/api/`、`types/` | Axios 请求与标准化类型 | 前端与后端的接口边界 |
| `frontend/src/services/`、`composables/` | 可复用纯函数、页面联动、地图状态 | 新增规则优先复用并写有意义的测试 |
| `frontend/src/styles/global.css`、`tailwind.config.js` | 颜色、间距、字号、控件与布局 token | 全站视觉参数来源 |
| `backend/app/api/` | HTTP 路由 | 输入输出与错误转换 |
| `backend/app/services/demo_data.py` | 程序生成地块与观测 | 默认模拟数据源 |
| `backend/app/services/mvp_data.py` | 场景、地图、趋势、对比与预警查询 | 主要业务服务 |
| `backend/app/services/database_data.py`、`models/`、`db/`、`alembic/` | 可选持久化适配、模型和迁移 | 保留正式层扩展，不作为默认演示依赖 |
| `backend/app/schemas/`、`core/metric_dictionary.py` | 数据结构与指标字典 | 不因视觉重构修改业务契约 |
| `backend/tests/` | 后端 19 项测试 | 验证模拟场景、查询、字典与持久化约束 |
| `frontend/src/services/__tests__/` | 四组 Node 服务测试 | 不等同于实际浏览器交互测试 |

## 六页重构分工

| 页面 | 文件 | 本轮处理 | 仍需查看实际画面 |
|---|---|---|---|
| 场景驾驶舱 | `OverviewPage.vue` | 重建为统计带、有效筛选、地图/详情、地块选择、趋势和预警；移除虚构传感器与农事装饰 | 地图首屏比例、详情长 ID、选中和历史日期切换 |
| 地图孪生 | `MapAnalysisPage.vue` | 筛选从地图浮层移至工作区工具带；统一地图、Inspector 和标题 | 窄屏筛选换行、地块定位与清除选择 |
| 地块画像 | `PlotDetailPage.vue` | 统一标题、字体、详情布局与面板样式，保留指标快照和时序逻辑 | 三栏在中等屏幕的可读性 |
| 指标对比 | `MetricComparePage.vue` | 五张统计卡收敛成轻量统计带；统一图表与筛选器 | 排名图、表格横向滚动和区域筛选 |
| 预警分析 | `WarningAnalysisPage.vue` | 统一统计带、地图、图表与状态标签 | 预警地图、明细高亮、窄屏操作 |
| 系统说明 | `SystemDocsPage.vue` | 去掉装饰场景，统一标题、正文和说明面板 | 文档抽屉、窄屏段落与长路径 |

## 已整理的重复与遗留

- 两套 `AppShell` / `AppSidebar`：实际布局在 `base`。`workbench` 同名文件改为兼容转发，避免维护两份外观，不移动目录。
- 两套状态组件：`StatusBadge` 与 `StatusTag` 共用 `utils/status.ts` 的状态及颜色映射；保留调用端接口。
- 两套标题组件：`CommandBar` 复用 `PageContainer`；顶栏只显示工作空间路径，页面内保留唯一主标题。
- 首页原有超过千行的页面与样式已收敛；趋势日期裁剪、缺失值保留和选择回退放入 `services/overview.ts`，以测试约束。
- `data/geojson`、`data/imports`、`deploy`、`scripts`、根 `tests`、`.github/workflows` 的已跟踪内容为占位文件，不代表导入、部署或 CI 已完成。
- `.worktrees`、`outputs`、`.venv`、`node_modules`、`dist` 属于本地工作区或运行产物；未进行批量删除，也未纳入本次提交。
- `.claude/settings.local.json` 已被历史提交跟踪；本轮保留，不在报告中复制其内容。

## 设计资产与文档层级

1. `docs/DESIGN_SYSTEM.md`：当前视觉实现规范。
2. `docs/FRONTEND_GUIDE.md`：当前组件边界与页面实现入口。
3. `docs/assets/workbench-concept-2026-09-05.png`：本轮布局概念图，不是实际页面截图；图中生成数值、logo、NDVI/传感器等内容不能作为业务需求或数据依据。
4. `docs/design-reference/`：历史六页参考图，保留作视觉对照；不能机械恢复其中已退出 MVP 的导入和真实数据语义。
5. `docs/assets/visual-target-map-analysis.png`：更早的地图参考，含旧版数据导入元素，不是当前功能清单。
6. `docs/superpowers/specs/` 与 `plans/`：历史决策和迁移计划。不要按旧计划再次安装 Tailwind 或删除 AntD；以代码和当前设计规范核对完成状态。
7. `docs/CHANGELOG.md`：按日期保存实施与验证证据，不改写历史“已通过”的范围。

## 当前验证与限制

- 本轮四组服务测试及前端 TypeScript/Vite 构建通过；新增历史日期、缺失点、区域切换、空图层选择测试。
- 构建仍提示 Cesium 大 chunk 与 VueUse PURE 注释位置；未以调整警告阈值隐藏这些提示。
- 内置浏览器返回：`The admin-enforced policy could not be verified, so access was not granted.` 因此未获取本轮运行截图、控制台日志或实际点击证据，也未改用其它通道绕过限制。
- 概念图对照中有意保留的差异：数据与文案使用实际 API；保留原项目 LandPlot 图标；不使用生成的农业图片代替 Cesium 地图；筛选在地图外；趋势位于底部以容纳可追溯详情。
- 在浏览器检查完成前，本轮状态为“重构实现与命令级验证完成，视觉效果待验收”，不是视觉重构最终完成。

## 接下来怎么继续

先打开六页验证最新实现，记录具体截图位置和问题，再做有针对性的视觉调整。优先首页与地图，然后画像/对比/预警，最后说明页。不要再次更换 UI 库、追加模拟控件或把构建通过当作审美达标。
