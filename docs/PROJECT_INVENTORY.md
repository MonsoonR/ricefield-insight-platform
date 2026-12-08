# 项目文件与改造现状

核对日期：2026-12-07（WP12）。用途：知道现有成果放在哪里、哪些代码正在生效、还差什么。此文件记录事实，不替代需求基线（`docs/PROJECT_PLAN.md`）和接口契约（`docs/API.md`）。

## 当前结论

- 2026-11-06 项目纠偏：定位改为"面向稻田水分管理与生育期识别的数字孪生平台"（大创兼毕设），先 Mock 后接真实传感器，只做智能提醒不做控制。见 `docs/REALIGNMENT_2026-11.md`。
- **第一阶段（Mock 数据）WP0 – WP12 已完成**：六页按新定位重写，2026-11-14 界面走查的 20 条问题与改进思路 A – G 全部落地（见 `docs/UI_REVIEW_2026-11-14.md`），WP12 完成全站验收与文档回写。
- WP14 情景推演 2026-12-07 完成：单独页面 `/irrigation-scenarios`，常规淹灌 vs 干湿交替（落干深度三档）。
- 尚未开始：WP13 模拟实时模式、WP15 真实传感器接入方案、WP16 仓库清理。
- 验收依据：`docs/RELEASE_CHECKLIST.md`（含 2026-12-07 核对结果）；使用说明：`docs/USER_MANUAL.md`；答辩：`docs/DEMO_SCRIPT.md`。
- 分支为 `main`；未来任务仍应现场查看 Git 状态。

## 文件导航

| 位置 | 现有内容 | 说明 |
|---|---|---|
| `frontend/src/main.ts`、`App.vue`、`router/index.ts` | 前端挂载、七个页面路由、打印模式监听（`installPrintMode`） | 页面名：场景驾驶舱、地图孪生、地块画像、指标对比、预警提醒、情景推演、系统说明 |
| `frontend/src/layouts/MainLayout.vue` | 使用 `base/AppShell` | 全局布局唯一入口 |
| `frontend/src/components/base/` | 外壳、导航、顶栏全局状态条（`GlobalStatusBar`）、图表（`EChartView`，含保存图片）、地图（`CesiumMapPanel`，含 `framePadding`、悬停、打印快照）、色阶图例、提醒卡、报告页眉与导出按钮、状态标签等 | 全站视觉与交互集中在这一层 |
| `frontend/src/components/ui/` | shadcn-vue / Reka UI 原子组件 | 保留 |
| `frontend/src/components/workbench/` | `PlotListRail`、`PlotInspector`（驾驶舱与地图孪生共用）、`GrowthStageTimeline`、命令栏与地图容器 | — |
| `frontend/src/components/map/` | 旧地块趋势组件 | 检查引用后维护 |
| `frontend/src/pages/` | 七个页面组件（六个业务页 + 情景推演） | 驾驶舱含沉浸 / 分栏两种布局 |
| `frontend/src/api/`、`types/` | Axios 请求与类型；`api/twin.ts` 为 v2 接口 | 与 `docs/API.md` 一致 |
| `frontend/src/services/` | 可测试的纯函数：色阶、地图叠加、地图着色方式（`mapColorModes`）、回放、驾驶舱图表、画像图表与视图、对比、提醒视图、报告导出、页面联动、情景推演（`scenarioView`） | services 之间不互相 import |
| `frontend/src/utils/` | 状态与级别映射、数据来源中文名（`labels.ts`）、ECharts 主题（`chartTheme.ts`）、打印模式（`printReport.ts`） | — |
| `frontend/src/stores/` | `playback.ts` 回放 store（日期、播放、倍速、选中地块） | 各页共享，由顶栏状态条初始化 |
| `frontend/src/styles/global.css`、`tailwind.config.js` | 设计 token（中性暖灰界面、数据语义色）、打印模式样式 | 参数见 `DESIGN_SYSTEM.md` |
| `backend/app/api/` | HTTP 路由 | — |
| `backend/app/services/mock/` | Mock v2 生成器 | 参数改 `config.py`，规则同步 `docs/IMPORT_GUIDE.md` |
| `backend/app/services/aggregation.py` | 小时 → 日聚合 | 阶段 B 真实数据复用 |
| `backend/app/services/reminder_rules.py`、`reminders.py` | 14 条规则与提醒生成 | 阈值为演示默认值 |
| `backend/app/services/mvp_data.py`、`twin_queries.py`、`twin_endpoints.py` | 场景、地图（含水位目标区间）、趋势、对比、设备、生育期、农事、提醒查询 | — |
| `backend/app/services/irrigation_scenarios.py` | 情景推演（WP14） | 参数为默认值，规则见 `docs/IMPORT_GUIDE.md` |
| `backend/app/services/database_data.py`、`models/`、`db/`、`alembic/` | 可选持久化 | 阶段 B 扩展 |
| `backend/app/schemas/`、`core/metric_dictionary.py` | 数据结构与指标字典 | — |
| `backend/tests/` | 后端测试（79 项） | — |
| `frontend/src/services/__tests__/` | 15 组 Node / SFC 测试（`package.json` 的 `test:*`） | 不等同于浏览器验收 |

## 页面现状

| 页面 | 文件 | 现状（2026-12-07） |
|---|---|---|
| 场景驾驶舱 | `OverviewPage.vue` | ✅ 1440×900 一屏；默认沉浸地图布局（可切分栏）；地块列表显示相对目标水位；悬停联动；时间轴回放；导出报告 |
| 地图孪生 | `MapAnalysisPage.vue` | ✅ 空间对比：着色方式（数值 / 相对目标 / 较前一天 / 较 7 天前）与最高最低摘要；与驾驶舱共用地块详情；下方全季趋势 + 设备状态 |
| 地块画像 | `PlotDetailPage.vue` | ✅ 身份栏（当日提醒级别）、生育进度、水位主图约 2/3 宽、分组指标快照、批次 / 提醒 / 农事；导出报告 4 页 |
| 指标对比 | `MetricComparePage.vue` | ✅ 趋势叠加（日 / 小时），"偏离目标"排行与默认高亮，区域对比，明细默认收起 |
| 预警提醒 | `WarningAnalysisPage.vue` | ✅ 五类统计、当日 / 全季、列表 + 地图 + 详情证据图，全季明细 |
| 情景推演 | `IrrigationScenarioPage.vue` | ✅ 落干深度三档、四张指标卡、逐时水位过程（阶段底色与降水）、累计灌水、水量平衡、分地块表与推演假设 |
| 系统说明 | `SystemDocsPage.vue` | ✅ 平台定位、五层架构示意图、四层孪生、数据阶段、规则 / 指标 / 设备表（来自 API） |

## 设计资产与文档层级

1. `docs/REALIGNMENT_2026-11.md`：纠偏原因与已确认决定。
2. `docs/PROJECT_PLAN.md`：需求基线。
3. `docs/DESIGN_SYSTEM.md`：视觉与布局规范（含 2026-11-14 视觉调整与沉浸布局参数）。
4. `docs/UI_REVIEW_2026-11-14.md`：界面走查问题清单与改进思路落地记录。
5. `docs/USER_MANUAL.md`、`docs/DEMO_SCRIPT.md`：使用说明与答辩脚本（2026-12-07 按实际画面重写 / 校对）。
6. `docs/assets/`、`docs/design-reference/`：早期概念图与参考图，只作视觉参考，图中数值不能作为业务依据。
7. `docs/superpowers/specs/`、`plans/`：历史决策与迁移计划，只作参考。
8. `docs/CHANGELOG.md`：按日期保存实施与验证证据。
9. `docs/thesis/README.md`：毕业设计（论文）要求摘要、时间节点、格式要点与准备清单；学院原始材料在 `docs/thesis/school-materials/`（只存本机，不入 Git）。

## 已知遗留

- `data/geojson`、`data/imports`、`deploy`、`scripts`、根 `tests`、`.github/workflows` 只有占位文件，不代表导入、部署或 CI 已完成。
- `.worktrees`、`outputs`、`.venv`、`node_modules`、`dist` 属于本地产物，未纳入提交。
- `backend/` 下有多个 pytest 临时目录因权限无法读取，见 WP16。
- 后端 `GET /api/analysis/warnings` 前端已不再调用，WP16 决定是否删除。
- `.claude/settings.local.json` 已被历史提交跟踪，保留不改。

## 接下来怎么继续

第一阶段已可用于答辩彩排。后续按 `docs/NEXT_ACTION_TODO.md`：WP15 真实传感器接入方案（需要硬件信息）、WP13 模拟实时模式、WP16 仓库清理。
