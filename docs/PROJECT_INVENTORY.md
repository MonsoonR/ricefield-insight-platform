# 项目文件与改造现状

核对日期：2026-11-06。用途：知道现有成果放在哪里、哪些代码正在生效、相对 v2 目标还差什么。此文件记录事实，不替代需求基线（`docs/PROJECT_PLAN.md`）和接口契约（`docs/API.md`）。

## 当前结论

- 2026-11-06 项目纠偏：定位改为"面向稻田水分管理与生育期识别的数字孪生平台"（大创兼毕设），先 Mock 后接真实传感器，只做智能提醒不做控制。见 `docs/REALIGNMENT_2026-11.md`。
- **后端 WP1 – WP3 与前端 WP4 – WP10 已完成：六页都已按新定位重写。** 接下来是 WP11 报告导出和 WP12 全站验收与文档回写。
- 前端技术栈（Vue 3 + Tailwind CSS + shadcn-vue / Reka UI + ECharts + Cesium）已就绪，不需要再迁移框架。
- 2026-11-05 已确认 Claude 内置浏览器可以访问本地开发服务，此前"浏览器被管理员策略拦截、无法视觉验收"的限制已解除。
- 核对时分支为 `main`，相对 `origin/main` 领先若干提交（未推送）。未来任务仍应现场查看 Git 状态。

## 文件导航

| 位置 | 现有内容 | v2 怎么用 |
|---|---|---|
| `frontend/src/main.ts`、`App.vue`、`router/index.ts` | 前端挂载与六页路由 | 路由不变；"预警分析"显示名改"预警提醒" |
| `frontend/src/layouts/MainLayout.vue` | 使用 `base/AppShell` | 全局布局唯一入口 |
| `frontend/src/components/base/` | 布局、导航、筛选、状态、表格、图表、Cesium | 全站视觉改这一层；新增色阶图例、比例尺等组件 |
| `frontend/src/components/ui/` | shadcn-vue / Reka UI 原子组件 | 保留 |
| `frontend/src/components/workbench/` | 命令栏、地图容器、对象详情、数值与状态 | 地图页仍在使用，不整目录删除 |
| `frontend/src/components/map/` | 地块趋势组件 | 检查引用后维护 |
| `frontend/src/pages/` | 六页业务组件 | WP6 – WP10 已重写 |
| `frontend/src/api/`、`types/` | Axios 请求与类型；`api/twin.ts` 为 v2 新接口 | 已同步；旧 `fetchWarnings` 已删除 |
| `frontend/src/services/`、`composables/` | 纯函数、联动、地图状态；色阶、回放、驾驶舱图表、画像图表、对比、提醒视图 | 页面逻辑放这里并测试；services 之间不互相 import |
| `frontend/src/stores/` | `playback.ts` 回放 store（日期、播放、倍速、选中地块） | 各页共享 |
| `frontend/src/styles/global.css`、`tailwind.config.js` | 颜色、间距、字号、控件 token | WP4 改为设计系统 v2 参数 |
| `backend/app/api/` | HTTP 路由 | WP3 扩展 |
| `backend/app/services/mock/` | Mock v2 生成器（WP1） | 参数改 `config.py`，规则同步 `docs/IMPORT_GUIDE.md` |
| `backend/app/services/aggregation.py` | 小时 → 日聚合（WP1） | 阶段 B 真实数据复用 |
| `backend/app/services/mvp_data.py` | 场景、地图、趋势、对比与预警查询，已基于 Mock v2 日聚合 | WP3 扩展新接口 |
| `backend/app/services/database_data.py`、`models/`、`db/`、`alembic/` | 可选持久化 | 阶段 B 扩展 |
| `backend/app/schemas/`、`core/metric_dictionary.py` | 数据结构与指标字典 | WP1 按 v2 修改 |
| `backend/tests/` | 后端测试 | WP1 起补"地块性格"和提醒测试 |
| `frontend/src/services/__tests__/` | 11 组 Node / SFC 测试（`package.json` 的 `test:*`） | 不等同于浏览器验收 |

## 六页现状

| 页面 | 文件 | 纠偏前（2026-11-05 实测） | 现状（2026-11-06） |
|---|---|---|---|
| 场景驾驶舱 | `OverviewPage.vue` | 1440×900 需滚动，只有质量预警 | ✅ WP6：一屏三栏、时间轴回放、地块列表、Inspector、设备与提醒 |
| 地图孪生 | `MapAnalysisPage.vue` | 默认无选中，右侧与趋势为空态 | ✅ WP7：色阶、图层面板、设备点、提醒高亮、比例尺、回放条、默认选中 |
| 地块画像 | `PlotDetailPage.vue` | 面积、品种、日期写死在前端 | ✅ WP8：字段 API 化、生育进度、水位目标带、事件与提醒历史；水位图主宽度布局留 WP12 |
| 指标对比 | `MetricComparePage.vue` | 排行柱从 0 开始，8 根柱几乎等高 | ✅ WP9：趋势叠加（日 / 小时）、坐标缩放、与均值差、区域对比 |
| 预警提醒 | `WarningAnalysisPage.vue` | 只有数据缺失 / 异常；地图视角过近 | ✅ WP9：五类提醒、当日 / 全季、列表 + 地图 + 详情证据图 |
| 系统说明 | `SystemDocsPage.vue` | 文字卡片堆叠，红绿渐变边界卡 | ✅ WP10：五层架构、四层孪生、数据阶段、规则 / 指标 / 设备表均来自 API |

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

WP1 – WP10 已完成。下一步是 WP11（报告导出：打印样式 + 图表保存图片），然后 WP12 全站两种尺寸截图验收并按实际画面回写用户手册与演示脚本。
