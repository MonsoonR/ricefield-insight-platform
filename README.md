# 稻田智研平台

稻田智研平台（RiceField Insight Platform）是**面向稻田水分管理与生育期识别的低成本数字孪生平台**，是大学生创新训练项目兼本科毕业设计。

主线：稻田环境感知（先 Mock，后接真实传感器）→ 田块空间映射 → 状态趋势分析 → 生育期与水分智能提醒 → 可视化演示（含历史回放）。

> 2026-11-06 项目已纠偏，原因和决定见 [纠偏记录](docs/REALIGNMENT_2026-11.md)。当前代码仍是纠偏前的版本，按 [工作包](docs/NEXT_ACTION_TODO.md) 逐步改造。

## 技术栈

| 层级 | 技术 |
|---|---|
| 前端 | Vue 3、TypeScript、Vite、Vue Router、Pinia、Tailwind CSS、shadcn-vue、Reka UI、lucide-vue-next、ECharts、CesiumJS、Axios |
| 后端 | FastAPI、Pydantic、SQLAlchemy、Alembic、Pytest |
| 默认数据层 | 后端 Mock 数据生成器 |
| 正式数据层 | PostgreSQL + PostGIS（接入真实传感器时启用） |
| 部署 | Nginx、Docker Compose |

## 页面

| 页面 | 目标内容 |
|---|---|
| 场景驾驶舱 | 一屏看全：地块列表、色阶地图、地块 Inspector、生育期时间轴与历史回放 |
| 地图孪生 | 指标色阶、设备点位、提醒高亮、图层开关、回放 |
| 地块画像 | 生育期进度、水位与阶段目标、环境、长势、设备、农事事件、提醒历史 |
| 指标对比 | 多地块趋势对比、排行、区域对比 |
| 预警提醒 | 水分 / 环境 / 生育期 / 设备 / 数据质量五类智能提醒，可追溯规则与读数 |
| 系统说明 | 五层架构、四层孪生、数据阶段、设备清单、提醒规则 |

## 当前开发入口

1. 先读 [纠偏记录](docs/REALIGNMENT_2026-11.md) 和 [项目计划](docs/PROJECT_PLAN.md)。
2. 按 [工作包](docs/NEXT_ACTION_TODO.md) 顺序实施，第一个是 Mock 数据 v2。
3. 文件导航看 [项目文件与重构现状](docs/PROJECT_INVENTORY.md)。

## 本地启动

```powershell
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
npm --prefix frontend run dev
```

默认不需要数据库或本地数据文件。

如需使用 PostGIS 正式层：

```powershell
$env:APP_DATA_BACKEND="postgres"
$env:DATABASE_URL="postgresql+psycopg://ricefield:ricefield@127.0.0.1:5432/ricefield"
backend\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

## 文档入口

| 文档 | 用途 |
|---|---|
| `docs/REALIGNMENT_2026-11.md` | 2026-11 纠偏记录：偏离清单、根因、已确认决定 |
| `docs/PROJECT_PLAN.md` | 项目定位、孪生分层、数据阶段、范围与成功标准（需求基线） |
| `docs/NEXT_ACTION_TODO.md` | 工作包、验收方式与可复制的提示词 |
| `docs/PROJECT_INVENTORY.md` | 现有代码、组件、资产与改造状态导航 |
| `docs/ARCHITECTURE.md` | 五层架构与前后端边界 |
| `docs/DATA_MODEL.md` | 场景、地块、设备、观测、生育期、农事、提醒等模型 |
| `docs/METRIC_DICTIONARY.md` | 指标字典（当前与 v2 目标） |
| `docs/API.md` | 后端 API 契约（当前与 v2 规划） |
| `docs/IMPORT_GUIDE.md` | Mock 数据生成规则与提醒规则 |
| `docs/DESIGN_SYSTEM.md` | 界面布局、视觉和交互规范 |
| `docs/FRONTEND_GUIDE.md` | 前端实现入口 |
| `docs/BACKEND_GUIDE.md` | 后端实现入口 |
| `docs/USER_MANUAL.md` | 页面使用说明（当前已实现版本） |
| `docs/DEMO_SCRIPT.md` | 答辩演示脚本（v2 目标） |
| `docs/RELEASE_CHECKLIST.md` | 第一阶段发布检查清单 |
| `docs/DEPLOYMENT.md` | 部署说明 |
| `docs/CLAUDE_WORKFLOW.md` | Claude 协作注意事项 |
| `docs/CODEX_WORKFLOW.md` | Codex 协作注意事项 |
| `docs/CHANGELOG.md` | 变更记录 |

## 开发协作

协作以 `AGENTS.md`、当前活跃分支和任务上下文为准。Claude 和 Codex 都可以参与开发，但必须先检查 `git status --short --branch`、最近提交和未提交改动，避免覆盖用户或其他工具的工作。

每次实际更新都必须同步 `docs/CHANGELOG.md`；涉及数据字段、指标编码、提醒规则、API、页面结构、设计规范、Mock 数据规则或部署方式时，同时更新对应专题文档。完成验证后创建 Git commit；纯文档改动可以跳过前后端完整测试，但最终说明必须写明原因。
