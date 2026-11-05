# 部署说明

## 本地演示

```powershell
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
npm --prefix frontend run dev
```

默认 Mock 模式不需要数据库和数据文件。

## 构建

```powershell
npm --prefix frontend run build
```

## 可选 PostGIS

PostGIS 是阶段 B 存放真实设备数据的正式数据层。启用方式：

```powershell
$env:APP_DATA_BACKEND="postgres"
$env:DATABASE_URL="postgresql+psycopg://ricefield:ricefield@127.0.0.1:5432/ricefield"
backend\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head
```

## 部署建议

- Nginx 托管前端静态资源，并反向代理 `/api` 到 FastAPI。
- 通过 Docker Compose 管理前端、后端和数据库。
- 答辩演示优先使用 Mock 模式，减少现场环境依赖；提前打开地图页确认卫星底图能加载，网络不稳定时依赖底图兜底。
- 阶段 B 接入真实传感器时，如选用 MQTT，需要额外部署消息代理与订阅写库服务；协议选型需先确认，再补充本节。
