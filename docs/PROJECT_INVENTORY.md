# 项目文件与改造现状

核对日期：2026-11-06。用途：知道现有成果放在哪里、哪些代码正在生效、相对 v2 目标还差什么。此文件记录事实，不替代需求基线（`docs/PROJECT_PLAN.md`）和接口契约（`docs/API.md`）。

## 当前结论

- 2026-11-06 项目纠偏：定位改为"面向稻田水分管理与生育期识别的数字孪生平台"（大创兼毕设），先 Mock 后接真实传感器，只做智能提醒不做控制。见 `docs/REALIGNMENT_2026-11.md`。
- **文档已改到 v2；WP1（Mock 数据 v2）、WP2（智能提醒规则引擎）已完成，页面仍是纠偏前的版本。** 接下来按 `docs/NEXT_ACTION_TODO.md` 做 WP3（API v2）。
- 前端技术栈（Vue 3 + Tailwind CSS + shadcn-vue / Reka UI + ECharts + Cesium）已就绪，不需要再迁移框架。
- 2026-11-05 已确认 Claude 内置浏览器可以访问本地开发服务，此前"浏览器被管理员策略拦截、无法视觉验收"的限制已解除。
- 核对时分支为 `main`，相对 `origin/main` 领先 3 个提交（未推送）。未来任务仍应现场查看 Git 状态。

## 文件导航

| 位置 | 现有内容 | v2 怎么用 |
|---|---|---|
| `frontend/src/main.ts`、`App.vue`、`router/index.ts` | 前端挂载与六页路由 | 路由不变；"预警分析"显示名改"预警提醒" |
| `frontend/src/layouts/MainLayout.vue` | 使用 `base/AppShell` | 全局布局唯一入口 |
| `frontend/src/components/base/` | 布局、导航、筛选、状态、表格、图表、Cesium | 全站视觉改这一层；新增色阶图例、比例尺等组件 |
| `frontend/src/components/ui/` | shadcn-vue / Reka UI 原子组件 | 保留 |
| `frontend/src/components/workbench/` | 命令栏、地图容器、对象详情、数值与状态 | 地图页仍在使用，不整目录删除 |
| `frontend/src/components/map/` | 地块趋势组件 | 检查引用后维护 |
| `frontend/src/pages/` | 六页业务组件 | 按 WP6 – WP10 重写 |
| `frontend/src/api/`、`types/` | Axios 请求与类型 | WP3 同步新接口类型 |
| `frontend/src/services/`、`composables/` | 纯函数、联动、地图状态 | 新增色阶、回放、时间轴等逻辑放这里并测试 |
| `frontend/src/stores/` | 尚无 | WP6 新增回放 store |
| `frontend/src/styles/global.css`、`tailwind.config.js` | 颜色、间距、字号、控件 token | WP4 改为设计系统 v2 参数 |
| `backend/app/api/` | HTTP 路由 | WP3 扩展 |
| `backend/app/services/mock/` | Mock v2 生成器（WP1） | 参数改 `config.py`，规则同步 `docs/IMPORT_GUIDE.md` |
| `backend/app/services/aggregation.py` | 小时 → 日聚合（WP1） | 阶段 B 真实数据复用 |
| `backend/app/services/mvp_data.py` | 场景、地图、趋势、对比与预警查询，已基于 Mock v2 日聚合 | WP3 扩展新接口 |
| `backend/app/services/database_data.py`、`models/`、`db/`、`alembic/` | 可选持久化 | 阶段 B 扩展 |
| `backend/app/schemas/`、`core/metric_dictionary.py` | 数据结构与指标字典 | WP1 按 v2 修改 |
| `backend/tests/` | 后端测试 | WP1 起补"地块性格"和提醒测试 |
| `frontend/src/services/__tests__/` | 五组 Node / SFC 测试 | 不等同于浏览器验收 |

## 六页现状与 v2 差距

| 页面 | 文件 | 现状（2026-11-05 实测） | v2 差距 |
|---|---|---|---|
| 场景驾驶舱 | `OverviewPage.vue` | 统计带 → 筛选 → 地图 + 单值详情 → 地块按钮 → 趋势 + 质量预警；1440×900 需滚动 | 一屏三栏、时间轴回放、地块列表、Inspector、设备与提醒 |
| 地图孪生 | `MapAnalysisPage.vue` | 工具带 + 地图；默认无选中，右侧、趋势、指标表均为空态 | 色阶、图层面板、设备点、提醒高亮、比例尺、回放条、默认选中 |
| 地块画像 | `PlotDetailPage.vue` | 版式尚可；面积、品种、日期写死在前端，农时与位置不符 | 字段 API 化、生育进度、水位目标带、事件与提醒历史 |
| 指标对比 | `MetricComparePage.vue` | 排行柱从 0 开始，8 根柱几乎等高；状态 100% 正常 | 趋势叠加、坐标缩放、粒度切换 |
| 预警分析 | `WarningAnalysisPage.vue` | 只有数据缺失 / 异常；地图视角过近并露出兜底底色 | 改为"预警提醒"，五类提醒、证据图 |
| 系统说明 | `SystemDocsPage.vue` | 文字卡片堆叠，红绿渐变边界卡 | 五层架构、四层孪生、设备 / 规则 / 指标表 |

## 设计资产与文档层级

1. `docs/REALIGNMENT_2026-11.md`：纠偏原因与已确认决定。
2. `docs/PROJECT_PLAN.md`：需求基线。
3. `docs/DESIGN_SYSTEM.md`：v2 视觉与布局规范。
4. `docs/assets/workbench-concept-2026-09-05.png`：布局概念图，可参考农田底图与色阶效果；图中数值不能作为业务依据。
5. `docs/design-reference/`：2026-06 的六页参考图，可参考地图色阶图例、图层控制、Inspector 结构；其中导入和养分为主的语义已过时。
6. `docs/assets/visual-target-map-analysis.png`：更早的地图参考，含旧版导入元素。
7. `docs/superpowers/specs/`、`plans/`：历史决策与迁移计划，只作参考，不按旧计划执行。
8. `docs/CHANGELOG.md`：按日期保存实施与验证证据。

## 已知遗留

- `data/geojson`、`data/imports`、`deploy`、`scripts`、根 `tests`、`.github/workflows` 只有占位文件，不代表导入、部署或 CI 已完成。
- `.worktrees`、`outputs`、`.venv`、`node_modules`、`dist` 属于本地产物，未纳入提交。
- `backend/` 下有多个 pytest 临时目录因权限无法读取，见 WP16。
- `.claude/settings.local.json` 已被历史提交跟踪，保留不改。

## 接下来怎么继续

WP1、WP2 已完成，下一步是 WP3（API v2），把设备、生育期、农事事件、提醒和色阶图例开放给前端；WP4（视觉 token）可以并行。WP3 完成前不要大改页面。
