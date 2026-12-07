# Claude 协作流程

## 当前定位

本文件记录 Claude 参与本项目时的协作注意事项，不再声明“Claude 优先”或“Codex 暂停”。项目当前真实开发方式是：Claude 和 Codex 都可以继续推进同一条数字孪生主线，统一遵守 `AGENTS.md`、`README.md` 的开发协作要求和当前活跃 Git 分支。

2026-11-06 起项目按 `docs/REALIGNMENT_2026-11.md` 纠偏：本项目是用户的大创兼毕业设计，定位为面向稻田水分管理与生育期识别的数字孪生平台。需求基线是 `docs/PROJECT_PLAN.md`，实施顺序是 `docs/NEXT_ACTION_TODO.md` 的工作包。文件与组件入口先看 `docs/PROJECT_INVENTORY.md`。

## 项目基准

- 项目身份：稻田智研平台（RiceField Insight Platform），大创兼毕业设计。
- 主线：环境感知（先 Mock，后接真实传感器）→ 田块空间映射 → 状态趋势分析 → 生育期与水分智能提醒 → 可视化演示（含历史回放）。
- 页面：场景驾驶舱、地图孪生、地块画像、指标对比、预警提醒、系统说明。
- 默认数据：后端 Mock 生成 `demo-ricefield-2025` 场景；v2 目标见 `docs/IMPORT_GUIDE.md`，当前代码仍是旧版（11 个养分类指标、按日）。
- 正式层：PostgreSQL + PostGIS，阶段 B 接入真实传感器时启用。
- 不做：外部客户数据、文件导入中心、自动控制、施肥用药处方。
- 页面需要而后端没有的数据，先补 Mock 数据与 API，不在前端写死，也不删需求里的展示。

## 分支使用

2026-11-06 核对时当前活跃分支为 `main`；此前的 `claude/digital-twin-dev` 记录保留作历史参考。后续仍默认使用现场核对的当前活跃分支；切换分支、push、创建 PR 或改写历史的授权要求保持不变。

每次任务开始先执行：

```powershell
git status --short --branch
git log --oneline -n 8
```

处理原则：

- 如果用户没有要求切换分支，继续在当前活跃分支工作。
- 如果工作区有未提交改动，先判断是否与本次任务相关；不得覆盖用户或其他工具的改动。
- 如果需要从 `main`、`codex/digital-twin-clean` 或其他分支重新开线，先说明原因并等待用户确认。
- 不直接 push 到 `main`、`codex/digital-twin-clean` 或其他受保护/基准分支。
- push、创建 PR、回合并基准分支、强制推送都必须先得到用户明确授权。

## 必须先确认的事项

以下事项不要直接修改，先提出建议并等待用户确认：

- 项目规划、技术栈、目录结构、第一阶段边界（已写入 `docs/NEXT_ACTION_TODO.md` 的工作包视为已确认）。
- 超出工作包描述的数据模型、指标字典、API 契约结构性调整。
- 新增未讨论依赖、设备接入协议（MQTT / HTTP）、大模型或机器学习模型、权限系统、复杂三维能力、后台定时报告、多项目管理或复杂空间分析。
- 恢复 Excel、GeoJSON、PDF、图片等文件导入主线，或新增真实数据文件。
- 改变当前分支策略、远端推送策略或发布流程。

## 当前禁止事项

- 不得提交真实客户数据文件、真实 Excel、真实 GeoJSON、客户 PDF、客户图片或可识别来源的数据材料。
- 不得在前端直接解析原始 Excel、GeoJSON、PDF 或图片。
- 不得把系统改回旧的数据导入平台。
- 不得新增 `/api/imports`、`/api/imports/{id}/report`、`/api/export/report` 等已移除接口；报告导出在前端用打印与图表导出实现。
- 不得输出施肥量、用药等处方，不得实现自动控制执行。
- 不得删除或绕过现有 docs 基准。
- 不得使用 `git reset --hard`、强制推送或覆盖他人改动，除非用户明确要求。

## 每次任务前检查

1. 阅读 `AGENTS.md`、`README.md` 和本文件。
2. 检查当前分支、工作区状态和最近提交。
3. 明确本次任务是否只改文档，还是涉及代码、接口、数据模型或页面行为。
4. 涉及数据字段、指标、API、页面结构、设计规范、模拟数据规则或部署方式时，先确定要同步的专题文档。
5. 行为变更优先补充或更新对应测试。

## 每次任务后收尾

1. 同步更新相关文档。
2. 必须更新 `docs/CHANGELOG.md`，按日期记录新增、修改、删除、文档更新和验证情况。
3. 运行与改动范围匹配的验证命令。
4. 用 `git status --short` 检查暂存范围，排除虚拟环境、缓存、真实数据文件、构建产物和无关文件。
5. 完成实际更新并通过相应验证后创建 Git commit。
6. 未经用户确认不推送远端、不创建 PR。

## 验证命令

完整验证：

```powershell
backend\.venv\Scripts\python.exe -m pytest backend\tests -q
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

仅文档变更且不涉及代码、配置、依赖、API 契约或运行时行为时，可以跳过完整验证，但最终回复必须明确说明。

涉及后端代码或 schema 时，至少运行 `backend\.venv\Scripts\python.exe -m pytest backend\tests -q`。

涉及前端代码、组件、服务或路由时，至少运行受影响的前端服务测试与 `npm --prefix frontend run build`。

## 文档同步规则

| 变更类型 | 必须更新文档 |
|---|---|
| 数据字段、指标编码 | `docs/DATA_MODEL.md`、`docs/METRIC_DICTIONARY.md` |
| API 路径、请求或响应结构 | `docs/API.md` |
| 页面结构、路由 | `docs/FRONTEND_GUIDE.md`、`docs/USER_MANUAL.md` |
| 设计规范 | `docs/DESIGN_SYSTEM.md` |
| Mock 数据生成规则、提醒规则与阈值 | `docs/IMPORT_GUIDE.md` |
| 项目范围、工作包 | `docs/PROJECT_PLAN.md`、`docs/NEXT_ACTION_TODO.md` |
| 后端服务、依赖 | `docs/BACKEND_GUIDE.md` |
| 部署方式 | `docs/DEPLOYMENT.md` |
| 协作流程 | `README.md`、`AGENTS.md`、`docs/CLAUDE_WORKFLOW.md`、`docs/CODEX_WORKFLOW.md` |
| 任意实际更新 | `docs/CHANGELOG.md` |

文档先于实现：架构、数据模型、API 契约和页面结构变更，先写或更新文档再写代码。

## Git commit 规则

- 提交前用 `git status --short` 检查暂存范围。
- 不提交 `.venv/`、`venv/`、`env/`、Python/pytest 缓存、`node_modules/`、`dist/`、`build/`、真实数据文件、`.env` 或无关修改。
- commit message 使用中文或英文均可，建议格式：`feat: ...`、`fix: ...`、`docs: ...`、`refactor: ...`、`chore: ...`。
- 每次实际更新至少包含一个对应的 `docs/CHANGELOG.md` 条目。
- 不使用 `--amend` 修改已推送提交，不使用 `--no-verify` 跳过 hook，除非用户明确要求。

## 最终回复

任务结束时说明：修改摘要、修改文件、CHANGELOG 条目、验证命令和结果、commit hash、是否 push。若未测试、未 commit 或未 push，明确原因。
