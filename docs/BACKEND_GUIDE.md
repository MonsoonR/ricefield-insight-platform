# 后端开发指南

## 技术栈

FastAPI、Pydantic、SQLAlchemy、Alembic、Pytest。

第一阶段不依赖 pandas 或 openpyxl，不实现 Excel 解析。Mock 生成、聚合和规则引擎用标准库实现即可；如确需新依赖，先确认。

## 启动

```powershell
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

默认使用 Mock 数据。

## 数据后端

| 模式 | 说明 |
|---|---|
| 默认 | `MvpDataStore` 使用 Mock 生成器（当前为 `demo_data.py`，v2 重写） |
| `APP_DATA_BACKEND=postgres` | `DatabaseDataStore` 从 PostgreSQL + PostGIS 读取；阶段 B 存放真实设备数据 |

## v2 服务划分（规划）

| 模块 | 职责 |
|---|---|
| `services/mock/`（或拆分为多个 `mock_*.py`，实施时确认） | 场景、地块、设备、气象、水量平衡、长势、调查、化验、农事事件、质量问题注入；集中配置与随机种子 |
| `services/aggregation.py` | 小时 → 日聚合，按指标字典的 `aggregation` |
| `services/growth_stage.py` | 有效积温与生育期估计 |
| `services/reminder_rules.py` | 规则定义与阈值（来自 `docs/IMPORT_GUIDE.md`） |
| `services/reminders.py` | 规则执行、提醒生成、解除判定、证据组装 |
| `services/mvp_data.py` | 现有查询服务，逐步改为调用上述模块 |

生成结果在应用启动时构建一次并缓存；测试中可直接调用生成函数并断言地块"性格"。

## 开发规则

- 路由函数只接收参数、调用 service、返回 schema。
- 业务逻辑放在 `app/services`，响应结构定义在 `app/schemas`。
- 规则阈值、农时、地块性格集中在配置里，不散落在代码中。
- 新增字段必须同步更新 `docs/DATA_MODEL.md` 和 `docs/API.md`；新增指标同步 `docs/METRIC_DICTIONARY.md`；改变生成或提醒规则同步 `docs/IMPORT_GUIDE.md`。
- 新增行为先写 Pytest，包括：每块地的性格确实体现、默认日期的未解除提醒数量在预期区间、提醒证据能找到对应读数、质量问题不被隐藏。

## 测试

```powershell
backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```

部分本地环境的系统临时目录有权限问题，可加 `--basetemp=backend\.pytest_tmp_local`。
