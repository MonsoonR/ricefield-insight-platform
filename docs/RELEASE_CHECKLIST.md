# 第一阶段发布检查清单

> 2026-11-06 纠偏版。第一阶段的范围已改为"水分管理与生育期数字孪生（Mock 数据）"，见 `docs/PROJECT_PLAN.md`。本清单是发布前逐项核对的依据；2026-12-07 WP12 已按本清单完成一轮核对，结果见各表"核对结果"列。

## 发布范围

- 发布对象：稻田智研平台第一阶段，用于大创中期 / 结题答辩、毕业设计展示和内部验收。
- 数据范围：后端 Mock 数据（`demo-ricefield-2025`），全部标注为模拟；不接入外部客户数据。
- 页面范围：场景驾驶舱、地图孪生、地块画像、指标对比、预警提醒、系统说明。
- 接口范围：`docs/API.md` 中第一阶段接口（含 v2 已实现部分）。

## 功能核对

| 项 | 通过标准 | 核对结果（2026-12-07） |
|---|---|---|
| Mock 数据 | 8 个地块位于水田上；水位、水温、土温、气温、湿度、降水、长势齐全；8 个地块性格均可在页面上看出来 | ✅ 地块贴合卫星图水田；全季 33 条提醒对应各地块设定：A02 渗漏（W01）、B02 排水不畅（W03 / W04）、B03 晚插（G02）、A03 离线（D01、Q01）、B01 突变（Q02）、B04 漂移（Q03）、A04 领先（G01），A01 为对照 |
| 生育期 | 每个地块有生育期记录；B03 明显晚于 A01；时间轴色带正确 | ✅ 时间轴上下两条色带；B03 触发"生育进程落后对照田" |
| 智能提醒 | 五类规则均有实例；每条提醒可追溯规则、阈值、生育期和读数；无处方类文案 | ✅ 水分 13、环境 1、生育期 15、设备 1、数据质量 3；详情含规则、阈值、触发值（带单位）、生育期、证据图与数据来源 |
| 地图 | 色阶着色、渐变图例、设备点、提醒高亮、图层开关、计算比例尺；后台切回不黑屏；底图失败有兜底 | ✅ 六页截图均正常；手机端比例尺已移到图例上方 |
| 驾驶舱 | 1440×900 一屏；默认有选中地块；回放联动 | ✅ 页面高 900；沉浸 / 分栏两种布局；列表与地图悬停联动 |
| 地块画像 | 字段全部来自 API；水位目标带与事件标记正确 | ✅ 水位主图约 2/3 宽，目标带随深水护胎动态变化 |
| 指标对比 | 趋势叠加；排行坐标轴不从 0 开始导致看不出差异 | ✅ 默认"偏离目标"排行并高亮偏离最大的地块；均值小数位按指标精度统一 |
| 预警提醒 | 三栏联动；证据图带阈值线 | ✅ |
| 情景推演 | 两种策略水量平衡闭合；三档落干深度可切换；标注"模型推演，非实测，不估算产量" | ✅ 默认 −15 cm 节水 24.3%，−20 cm 出现敏感期根层缺水；1440×900 与 390×844 截图无重叠、无横向滚动（2026-12-07） |
| 系统说明 | 五层架构、四层孪生、设备 / 规则 / 指标表来自 API | ✅ 架构为分层示意图；手机上规则表在自身区域内滑动 |
| 报告导出 | 打印预览排版正确，含"模拟数据"标注 | ✅ 驾驶舱 2 页、画像 4 页（无头 Edge 打印 PDF 核对，2026-11-14）；建议答辩前在真实浏览器里实际导出一次 |

## 不做事项

- 外部客户真实数据、文件导入中心、导入报告。
- 自动控制执行、施肥用药处方、确定性病害诊断。
- 权限系统、多项目管理、复杂三维资产、复杂空间分析、后台定时报告。
- 不恢复 `/api/imports`、`/api/imports/{id}/report`、`/api/export/report`。

## 验证命令

```powershell
backend\.venv\Scripts\python.exe -m pytest backend\tests -q --basetemp=backend\.pytest_tmp_release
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

浏览器验收：六页在 1440×900 与 390×844 下截图；额外留存回放播放中两帧、提醒详情、打印预览。检查无白屏、无关键控制台错误、无页面级横向滚动、文字不溢出、地图非黑屏。

2026-12-07 核对：后端 73 项、前端 13 组测试与构建通过；六页两种尺寸截图无页面级横向滚动、无错误态（截图保存在仓库外）。注意：内置浏览器窗格隐藏时页面在后台运行，`ResizeObserver` 与逐帧回调暂停，会出现地图尺寸不更新等假象，验收以前台浏览器为准；无头浏览器中 Cesium 地块与底图加载较慢，截图前至少等待 15 – 30 秒。

## 数据合规检查

- 仓库中没有外部客户 Excel、GeoJSON、PDF、图片或可识别来源数据。
- 所有 Mock 数据在来源与页面上标注为模拟。
- 指标都在指标字典中；观测为长表并保留地块、设备、指标、值、时间、批次、来源、质量标记。
- 缺失、异常、漂移、设备离线没有被隐藏。

## 已知风险

- Cesium 卫星底图依赖外部服务与网络，答辩前提前加载并确认兜底可用。
- 构建保留 Cesium 大 chunk 与 VueUse PURE 注释提示。
- 提醒阈值与农时为演示默认值，不能描述为经过田间验证的农技标准。
- 部分本地环境系统临时目录有权限问题，Pytest 使用仓库内 `--basetemp`。

## 进入阶段 B 前置条件

- WP15 真实传感器接入方案经用户确认（协议、设备注册、校准、补传）。
- PostgreSQL + PostGIS 表结构、迁移与回滚方案确认。
- 真实读数与 Mock 读数的切换方式确认，前端无需改动。
