# 变更记录

## 2026-12-08（毕业设计材料归档）

### 文档

- 新增 `docs/thesis/README.md`：整理学院毕业设计过程化管理规定（流程、成绩权重、红线）、论文格式模板要点、白板注意事项、开题报告 / 外文翻译 / 任务书 / 中期检查表 / 代码清单要求，结合本项目列出注意事项（模拟数据须如实说明、程序可运行、阈值依据、严禁 AI 堆叠）和待向指导教师确认的问题。
- 学院原始材料重命名后放入 `docs/thesis/school-materials/`，并加入 `.gitignore`（样例含往届学生信息，只保存在本机）。
- `PROJECT_INVENTORY.md` 文档层级补充 `docs/thesis/`。

### 验证

- 已逐份阅读 PDF、Word 模板（经 Word 导出文本并读取页面设置）与三张照片；`git status` 确认 `school-materials/` 未进入暂存区。

## 2026-12-07（WP14 情景推演：常规淹灌 vs 干湿交替）

### 新增

- 新页面"情景推演" `/irrigation-scenarios`（侧栏位于预警提醒与系统说明之间）：同一季模拟气象、同样的田块条件下，比较常规淹灌与干湿交替的全季灌水量、灌水次数、水量平衡、逐时水位过程与敏感期根层缺水风险。干湿交替落干深度可切 −10 / −15 / −20 cm，分地块表点击行切换水位图地块。页面常驻"模型推演，非实测，不估算产量"。
- 后端 `services/irrigation_scenarios.py`：两种策略的阶段规则（常规淹灌 3 – 8 cm 不晒田；干湿交替返青与抽穗前 7 天至扬花浅水 3 – 5 cm、分蘖末晒田、其余时段落干到触发线再灌到 5 cm；两者都做深水护胎、成熟前 7 天断水），按理想执行推演，在储水量空间记账，水量平衡闭合；按落干深度缓存。
- 接口 `GET /api/analysis/irrigation-scenarios?plot_id&awd_threshold_cm`（落干深度只接受 10 / 15 / 20），结构见 `docs/API.md`；`schemas/twin_api.py` 新增对应结构，前端 `types/api.ts`、`api/twin.ts` 同步。
- 前端 `services/scenarioView.ts`（指标卡、水位过程图含阶段底色与倒挂降水、累计灌水、水量平衡柱图、分地块行）与 `test:scenario-view`。

### 结果（默认参数）

- −15 cm：全场灌水 24,306 → 18,388 m³，节水 24.3%（分地块 17.2% – 28.4%），主要来自渗漏减少（308 → 214 mm），敏感期无根层缺水。
- −20 cm：节水 30.2%，但拔节孕穗、抽穗扬花期 8 块田合计 978 小时水位低于 −15 cm。
- −10 cm：只节水 4.3%，个别地块反而多用水（复水频繁、雨后排水增加）。

### 修改

- 实现中发现干湿交替在深水护胎结束后把护胎水主动排到 5 cm，导致排水量反比淹灌多；改为干湿交替时段与常规淹灌用同一排水上限（8 cm），余水任其自然消落。
- 导航测试改为七项；系统说明页"管理孪生"补充情景推演；手机导航抽屉的说明文字不再写"六个页面"。

### 文档

- `API.md` 接口总览与字段说明（从"未实现"移出）；`IMPORT_GUIDE.md` 新增情景推演规则与三档结果表；`USER_MANUAL.md` 新增第 8 节；`DESIGN_SYSTEM.md` 新增页面规范与配色；`DEMO_SCRIPT.md` 新增可选演示与两条追问；`BACKEND_GUIDE.md`、`FRONTEND_GUIDE.md`、`ARCHITECTURE.md`、`PROJECT_PLAN.md`、`PROJECT_INVENTORY.md`、`NEXT_ACTION_TODO.md`、`RELEASE_CHECKLIST.md`、`CLAUDE_WORKFLOW.md`、`CODEX_WORKFLOW.md` 同步。

### 验证

- 后端 79 项（新增 6 项：水量平衡闭合、节水方向、敏感性单调、阶段划分、接口结构与校验）、前端 15 组测试、`vue-tsc` 与构建通过。
- 浏览器：1440×900 与 390×844 截图无重叠、无页面级横向滚动；切换 −20 cm 后节水 30.2%、根层缺水卡变红，点击 B03 行水位图切换，控制台无错误。验收中修复：滚轮被图表缩放拦截（改为 Ctrl + 滚轮）、降水轴名与时间轴 / 图例重叠、阶段名称在窄屏重叠（移到图下图例）、负号统一为"−"。
## 2026-12-07（页面评估问题修正：数据口径、地图孪生空间对比、细节）

### 修复

- 水位目标带在晒田（−15 ~ 0 cm）、灌浆（−15 ~ 3 cm）、成熟（−25 ~ 0 cm）阶段被画成 0 cm 以上的深水带：ECharts 默认 `samesign` 把负的下限和正的宽度分开堆叠，改为 `stackStrategy: 'all'`（驾驶舱、地图孪生、地块画像共用）。
- 水分提醒的持续时间前后矛盾（描述"连续 14 小时"、详情"23:00 起 · 9 小时"）：W01 – W04 文案改为"自 07-21 18:00 起低于 2 cm，共 14 小时"；详情时间行改为"23:00 触发 · 08:00 解除（提醒 9 小时）"，全季明细列名改为"提醒时长"。
- 田面水位"读数合理范围"−15 ~ 6 cm 与深水护胎 20 cm 矛盾：改为 −30 ~ 25 cm（传感器可信范围，不代表农艺目标）。
- 深水护胎一结束目标上限就从 20 cm 跳回 6 cm，07-22 地块列表 7 块"偏高"：新增 24 小时退水期，上限线性降回阶段上限（07-22 正午 13 cm）。07-22 只剩 B02 偏高 1.7 cm；B02 排水不畅改在 07-23 06:00 触发 W04；07-22 活跃提醒由 4 条变为 3 条，全季仍 33 条。
- 地块详情"当日提醒 2 条"与列表角标"1"对不上：改为"本地块 1 条 · 全场 1 条"，角标悬停说明含当天已解除。

### 新增

- 地图孪生定位为空间对比，新增着色方式：数值 / 相对目标（仅田面水位）/ 较前一天 / 较 7 天前，图例与标签随之切换，工具栏摘要显示最高最低（相对目标显示偏离最大）地块（`services/mapColorModes.ts`，`test:map-color-modes`）。

### 修改

- 地块详情小水位图纵轴只留两档刻度，不再挤成一团。
- 地块画像：身份栏去掉与编号重复的"试验一区-A02"，只写分区；品种名列宽随内容不再折行（品种名改为"寒地粳稻（模拟）"）；观测批次表去掉批次编号与几乎全空的备注列，异常说明并入数据质量；追肥记录去掉开发备注式括号说明。
- 指标对比：区域均值等小数位按指标精度统一；指标说明的频率与聚合方式改为中文（"每小时采样 · 按日取均值"）；系统说明指标字典频率列同样中文化。
- 模拟设备电量：各节点季初电量与日耗电不同，不再整齐划一，整季仍高于低电量阈值。

### 文档

- `DEMO_SCRIPT.md`（07-22 提醒 3 条、B02 退水期说明、W01 时间口径、对比环节改为地图孪生相对目标 / 较 7 天前）、`USER_MANUAL.md`、`DESIGN_SYSTEM.md`（地图孪生定位与着色方式色阶）、`API.md`、`IMPORT_GUIDE.md`（退水期、电量、文案口径）、`METRIC_DICTIONARY.md`、`RELEASE_CHECKLIST.md`、`PROJECT_INVENTORY.md`、`FRONTEND_GUIDE.md` 与工作流文档同步。

### 验证

- 后端 73 项通过（更新 07-22 提醒数断言，新增退水期目标带与 W01 文案断言）；前端 14 组测试通过（新增着色方式测试、地图页着色用例、目标带堆叠断言）；`vue-tsc` 与 `vite build` 通过。
- 无头 Edge 1440×900 截图核对驾驶舱、地图孪生、地块画像、指标对比、预警提醒；内置浏览器逐一点击四种着色方式，图例、标签与摘要正确。
## 2026-12-07（界面去除项目背景文字，统一为业务系统口吻）

### 修改

- 侧栏底部"大创 · 毕业设计"改为"稻田水分管理与生育期数字孪生"。
- 系统说明页：去掉"大学生创新训练项目兼本科毕业设计"和仓库文档索引；"团队自有传感器""论文拓展""导师""待确认""阶段 A / B"等开发过程用语改为系统用语（现场传感器、接入后、按当地农技规范校准等）；"边界"改为"使用边界"。
- 页面上的英文"Mock"统一改为"模拟"（地块详情、地图孪生设备说明、画像农事来源、报告页眉数据模式）；报告页眉与规则依据中的"演示默认值 / 演示默认阈值"改为"系统默认值 / 默认阈值"。
- 后端场景名"稻田数字孪生演示场景 2025"改为"前郭灌区试验田 2025 季"；地块数量卡注释、长势指数说明、地块几何来源说明去掉 Mock / 演示字样。
- 模拟数据标注全部保留（顶栏"模拟数据"、报告页眉"模拟数据 · 非真实采集"、来源说明"非真实采集"）。

### 文档

- `DESIGN_SYSTEM.md` 数据真实性规则新增第 5 条：界面以业务系统口吻表述的用词约定；系统说明页规范去掉文档索引。
- `USER_MANUAL.md` 同步场景名与系统说明页内容。

### 验证

- 后端 73 项、前端 13 组测试与构建通过；重启后端后浏览器核对六页，页面文字不再出现大创、毕业、答辩、导师、论文、团队、Mock、演示、待确认、docs/ 等字样。
## 2026-12-07（WP12 全站验收与文档回写）

### 修复

- 手机端（390 宽）地图孪生、驾驶舱等页面的比例尺与色阶图例重叠：比例尺移到图例上方右侧。
- 手机端地块画像水位主图标题被"全季 / 近 14 天"切换挤压：标题区换行。
- 手机端系统说明规则表"触发条件"列被压成一两个字一行：表格最小宽度 760px，在自身区域内横向滑动。
- 预警提醒详情的数据来源重复显示批次全名：`shortBatchId` 只显示批次日期（如"批次 07-21"）。

### 文档

- `USER_MANUAL.md` 按实际画面重写：启动、全站通用（导航、顶栏状态条、颜色与状态、导出报告与保存图片）、六页逐页说明、常见问题。
- `DEMO_SCRIPT.md` 按当前 Mock 数据逐句校对：从 07-15 播放到 07-22，A02 渗漏与未做深水护胎、W01 触发值 0.9 cm 持续 9 小时、对比页 7 块偏离目标；补充可选加分操作和动态目标带追问；明确不演示实时刷新。
- `RELEASE_CHECKLIST.md` 增加"核对结果（2026-12-07）"列与本轮核对说明（含窗格隐藏与无头浏览器的注意事项）。
- `PROJECT_INVENTORY.md` 更新文件导航与六页现状；`NEXT_ACTION_TODO.md` 标记 WP12 完成，修正 WP8 与改进思路 A – G 的过期备注。

### 验证

- 后端 `pytest` 73 项通过；前端 13 组测试通过；`vue-tsc` 与 `vite build` 通过。
- 六页在 1440×900 与 390×844 下截图（无头 Edge）：无页面级横向滚动、无错误态、地图非黑屏；手机端修复项复拍确认。
## 2026-11-14（驾驶舱沉浸地图布局：改进思路 F 进阶版）

### 新增

- 驾驶舱默认"沉浸地图"布局：地图铺满主区，地块列表、地块详情、生育期时间轴以半透明浮层叠在地图上，两张图留在下方；标题栏"沉浸地图 / 分栏"切换并记在本机浏览器；窄屏与打印自动分栏。
- `CesiumMapPanel` 新增 `framePadding`：工具、图层面板、图例、比例尺、着色指标选择按浮层边距让位；取景按可见区域拉远并平移，把地块放进浮层之间；布局切换或高度变化后两帧再重新取景；进入打印模式时按无浮层重新取景、同步调整画布尺寸后再截图。

### 修改

- 驾驶舱底部两张图在打印时也不再画 ECharts 图例，统一使用标题里的图例，避免重复。
- 沉浸布局下图例只留色带与刻度。

### 文档

- `UI_REVIEW_2026-11-14.md` 中 F 进阶版改为已完成；`DESIGN_SYSTEM.md`、`USER_MANUAL.md` 补充沉浸布局。

### 验证

- 前端 13 组服务测试、类型检查与构建通过。
- 无头 Edge 1440×900：沉浸布局页面高 900，8 块田完整落在浮层之间；脚本点击"分栏"再点"沉浸地图"，画布宽度随布局 1192 → 626 → 1192 同步、地图高度 558，两种布局取景都正常。沉浸布局下导出报告：PDF 为分栏版式，地图快照按分栏重新取景。
- 内置浏览器窗格处于隐藏状态时页面在后台运行，`ResizeObserver` 与逐帧回调不触发，会出现地图高度停在初始值、切换后画布不更新的假象；以前台无头浏览器结果为准。

## 2026-11-14（界面走查剩余问题与 UI 改进思路 A – G）

### 修改

- 剩余问题 U09 – U12、U14、U15、U17 – U20 全部处理（详见 `docs/UI_REVIEW_2026-11-14.md` 第三部分）：明细默认收起 / 只在全季显示；侧栏去重复标注；"Cesium 地图孪生"改"地图孪生"并重写六页副标题；地图工具栏精简；内部编码改中文；触发值补单位与文案精简；日期统一由顶栏初始化与切换；指标对比按偏离目标排行并默认高亮；驾驶舱地块列表显示相对目标状态；系统说明架构图、设备分组。
- 改进思路：A 正常安静；B 中性暖灰界面与新的导航选中态；C 字号四档、去除卡片嵌套；D 全站 ECharts 主题、通用单指标折线、小图图例移入标题；E 顶栏全局状态条（日期 / 播放 / 生育期 / 数据模式 / 设备 / 提醒）；F 地图轻量融入（底图降饱和提亮、中性容器）；G 列表与地图双向悬停联动、地块填充色渐变。F 进阶版（地图铺满 + 浮动面板）按原建议需单独拍板，未实施。
- 画像报告打印由 5 页压到 4 页；驾驶舱加载失败时"重新加载"按钮不再被拉伸。

### 新增

- 后端：田面水位地图图层的地块属性新增 `target_min`、`target_max`、`target_name`（当日目标区间，与地块水位序列目标带同源），`test_api_v2.py` 增加一致性断言。
- 前端：`base/GlobalStatusBar.vue`、`utils/chartTheme.ts`、`utils/labels.ts`、`overviewCharts.buildMetricLineOption`、`compareView.targetDeviations / mostOffTarget`（及"偏离目标"排行）、`mapAnalysis.targetStatus`，并补对应服务测试。

### 文档

- `UI_REVIEW_2026-11-14.md` 全部问题标为已修（U01 为误报）并补第二轮落地记录与 A – G 状态表；`DESIGN_SYSTEM.md` 新增"2026-11-14 视觉调整"并标注顶栏状态条已实现、画像打印 4 页；`API.md` 补地图图层目标区间字段；`USER_MANUAL.md` 新增"全站调整"；`FRONTEND_GUIDE.md` 同步。

### 验证

- 后端 73 项测试通过；前端 13 组服务测试（`test:map-page` 14 项）、类型检查与构建通过。
- 无头 Edge 1440×900 截图核对六页：驾驶舱页面高 900（无滚动）、地块列表显示相对目标状态、顶栏状态条正常；指标对比默认高亮 B02 且"7 块偏离目标"；预警页地图正常、当日模式无明细表；系统说明架构图与设备分组正常；地图孪生工具栏精简。390×844 核对驾驶舱与指标对比（顶栏只显示日期、播放与提醒）。画像打印 PDF 为 4 页，直接打开画像页数据日期为 07-22。
- 内置浏览器实测悬停联动：鼠标移到列表 B02，地图 B02 出现白色描边；移到地图 B02，列表 B02 行高亮、光标变手型。地块颜色渐变为动画效果，未做录屏核对。

## 2026-11-14（界面走查修复：P0 与 U06 – U08）

### 修复

- U02 预警页地图偶发停在远景：`CesiumMapPanel` 初始取景改为用地块坐标算包围球、同步设置相机，不再等数据源渲染；范围不变时不重新取景。
- U03 "正常"多义：`StatusTag` 新增 `quiet`；画像身份栏改为当日最高提醒级别；指标卡只在读数异常时标注；对比页"演示正常范围"改为"读数合理范围"，表头改"读数质量"。
- U05 驾驶舱一屏：高度按主区实际内边距计算（1440×900 页面高 900，无滚动）；详情提醒最多列 2 条并给出余数入口，"地块画像"入口移到详情顶部，环境数值 3 列。
- U13 图表参考线标签：当前日期竖线不再被标成"田面""17 °C 冷害线"；田面标签放在线左端内侧；气象图图例居中。

### 修改

- U04、U08、U16 地块画像重排：身份栏合并基础信息并显示监测设备与数据截至日期；水分管理主图约 2/3 宽，右侧"其他指标"；指标快照按田间监测 / 长势与调查 / 土壤化验分组，变化改为差值、中性色；批次来源显示中文。
- U06、U07 地图孪生：右侧改用驾驶舱同一 `PlotInspector`；下方改为着色指标全季趋势 + 设备状态，删除"当前筛选摘要"与"关键指标表"。

### 新增

- `services/plotProfileView.ts`（设备名、指标分组、差值、当日提醒）与 `test:plot-profile-view`；`mapOverlays.collectLonLatPoints` 及测试。

### 文档

- `UI_REVIEW_2026-11-14.md` 更新状态并补修复记录（U01 判定为长截图假象，非页面问题）；`USER_MANUAL.md`、`FRONTEND_GUIDE.md` 同步；测试命令清单加入 `test:plot-profile-view`。

### 验证

- 前端 13 组服务测试（`test:map-page` 14 项，测试替身补充 `fetchReminders`）、类型检查与构建通过。
- 无头 Edge 1440×900 截图核对驾驶舱（页面高 900）、地块画像、地图孪生（页面高 1299）、预警页地图；内置浏览器核对预警页地图 3 秒内取景正确，从驾驶舱进入 A02 画像显示"当日预警 · 2 条"，切换预警页与地图孪生无控制台报错。
- 画像页打印用无头 Edge 重新导出 PDF 核对：版式正确，但从 3 页变为 5 页（身份栏 + 生育进度；水位 + 其他指标；指标快照；提醒与农事；批次表），各块不跨页导致留白偏多，留待视觉调整时压缩。
- 未重新做 390×844 手机截图。

## 2026-11-14（界面走查记录）

### 文档

- 新增 `docs/UI_REVIEW_2026-11-14.md`：六页走查发现的 20 条问题（P0 5 条、P1 5 条、P2 10 条，编号 U01 – U20，含页面、现象、建议与状态），以及 UI 改进思路 A – G 与推进方式（建议，待确认）。
- `NEXT_ACTION_TODO.md` 的 WP12 引用该清单。

### 验证

- 仅文档变更，未改代码，未运行测试。走查依据为无头 Edge 截图：1440×900 六页全页，390×844 驾驶舱、地图孪生、地块画像、预警提醒；截图保存在仓库外。

## 2026-11-14（WP11 报告导出）

### 新增

- 驾驶舱、地块画像增加"导出报告"：浏览器打印（A4 横向，可另存为 PDF），打印时文档标题设为"稻田智研_驾驶舱报告_日期""稻田智研_地块画像_地块_日期"，作为 PDF 默认文件名。
- 打印页眉 `ReportHeader`：报告名、场景、数据日期、地块、数据模式、导出时间，"模拟数据 · 非真实采集"标签（数据模式不是真实传感器时一律显示），以及"提醒只作提示、需结合田间实际确认"。
- 图表保存图片：`EChartView` 新增 `saveName` 属性，右上角按钮用 ECharts `getDataURL` 导出 2 倍像素白底 PNG；已用于驾驶舱两张图、画像生育进度图与趋势图。
- `utils/printReport.ts`（打印模式、打印前准备、下载）、`services/reportExport.ts`（文件名、数据模式标注、页眉字段）与测试 `test:report-export`、`ReportExportButton`。

### 修改

- 打印版式写在 `html.rf-print` 下：打印前先进入打印模式，页面按 277 mm 宽排版，图表无动画同步重绘，Cesium 地图截图代替 WebGL 画布；`main.ts` 安装 beforeprint / afterprint 监听，Ctrl+P 也走同一流程。
- 驾驶舱打印：第 1 页地图 + 详情（地块列表不打印），第 2 页时间轴与两张加高的图；时间轴播放控件、地图工具、着色指标下拉不打印。
- 地块画像打印：页眉代替页面标题栏；指标快照压成 6 列；趋势图整宽；提醒与农事列表取消滚动限高；趋势下拉与范围切换不打印；趋势下拉外包一层以便隐藏。
- `DataTable` 翻页按钮不打印，改为注明"打印第 x / y 页"；`AppShell`、`AppHeader`、`PageContainer`、`PlotInspector` 增加打印用 class。

### 文档

- `DESIGN_SYSTEM.md` 补充已实现的打印规格；`FRONTEND_GUIDE.md` 增加打印样式约定；`USER_MANUAL.md` 新增"导出报告与保存图片"；`NEXT_ACTION_TODO.md`、`PROJECT_INVENTORY.md` 同步；测试命令清单加入 `test:report-export`。

### 验证

- 前端 12 组服务测试、类型检查与构建通过；未新增依赖。
- 打印核对：用无头 Edge（CDP `Page.printToPDF`，打印媒体）导出驾驶舱与 A02 地块画像 PDF 逐页查看——驾驶舱 2 页（页眉、地图快照与图例、详情；时间轴与两张按 502 px 宽重绘的图），画像 3 页（身份栏与生育进度；快照与整宽趋势；提醒、农事与批次表）。
- 内置浏览器：拦截 `window.print` 验证按钮流程——打印时根元素带 `rf-print`、标题为"稻田智研_地块画像_A02_2025-09-30"、趋势图宽 1009 px，结束后恢复；拦截下载验证两张图导出为 PNG，文件名带地块与日期。
- 未在真实打印对话框中手动点"另存为 PDF"；无头 Edge 与桌面 Chrome 的打印排版机制相同，但仍建议答辩前实际导出一次确认。

## 2026-11-06（WP9 指标对比与预警提醒、WP10 系统说明）

### 修改

- 指标对比页重写：日期与回放 store 共用并可逐日切换；筛选为指标（标注核心 / 辅助 / 派生 / 化验）、区域、趋势范围（前后各一周 / 近 30 天 / 全季）、趋势粒度（按日 / 按小时，仅小时频率指标可选）；主图为多地块趋势叠加（时间轴取各地块并集，离线时段断开；按日画当前日期竖线，按小时给当天加底色）；区域对比卡（均值、最高、最低，缺失不计入）；当日排行支持"数值（按 `scale_hint` 缩放）/ 与均值差"，非正常质量用橙色；指标说明来自字典；明细表点击行高亮曲线并可跳转画像 / 地图。
- 预警分析页改名"预警提醒"（导航、路由标题、页面联动），数据改用 `/api/reminders` 与 `/api/reminders/{id}`：当日活跃 / 全季切换；五类统计卡（条数 + 最高级别，可点击筛选）；类别 / 级别 / 地块筛选；三栏为提醒列表、水位地图（选中提醒地块高亮）、详情（规则、阈值、触发值、生育期、持续时间、建议、证据读数小图与阈值虚线、依据与来源）；底部明细表。
- 系统说明页重写：定位与数据模式、五层架构（阶段 A / B 对照）、四层孪生、数据阶段 A / B / C、系统边界、提醒规则表、指标字典、设备清单（测量项显示中文名，按回放日期的在线状态与电量），均来自 API；去掉红绿渐变边界卡。

### 新增

- `services/compareView.ts`（与均值差、区域统计、趋势叠加、排行图）与 `test:compare-view`。
- `services/reminderView.ts`（类别统计、排序、阈值解析、持续时长、证据图、生育期中文名）与 `test:reminder-view`。

### 删除

- 前端 `fetchWarnings`、`WarningItem` / `WarningsResponse` 类型、只剩测试使用的 `services/twinAnalysis.ts` 及 `test:twin-analysis`。前端已不再调用 `GET /api/analysis/warnings`；后端接口与测试暂保留，WP16 决定是否删除（已在 `docs/API.md` 标注）。

### 文档

- `USER_MANUAL.md` 新增三页新版说明并标注旧版小节仅作参考；`FRONTEND_GUIDE.md`、`PROJECT_INVENTORY.md`、`NEXT_ACTION_TODO.md`、`API.md` 同步；`CLAUDE_WORKFLOW.md`、`CODEX_WORKFLOW.md`、`FRONTEND_GUIDE.md`、`RELEASE_CHECKLIST.md` 的测试命令更新为现有 11 组。

### 验证

- 前端 11 组服务测试、类型检查与构建通过（保留 Cesium 大 chunk 提示）。
- 浏览器 1440×900：指标对比默认 07-22 田面水位，区域对比一区 7.3 cm / 二区 9.28 cm，排行 B02 最高、A02 最低，按小时粒度显示原始读数与当天底色；预警提醒当日活跃 4 条（水分 2、环境 1、生育期 1），详情 A02 W01 阈值 ≥ 2 cm、触发值 0.9、拔节孕穗期，证据图带阈值线，地图按水位着色并高亮 A02；系统说明规则 14 条、指标 18 个、设备 9/9 在线。
- 浏览器 390×844：三页无页面级横向滚动（宽表格在自身容器内滚动）。

## 2026-11-06（WP7 地图孪生页、WP8 地块画像）

### 修改

- 地图孪生页（增量改造，保留原有筛选、搜索、清除、路由定位与过期响应处理）：默认指标田面水位、默认日期取回放日期；与回放 store 双向同步日期、共享选中地块；首次进入且无路由地块时默认选中（沿用驾驶舱选择或提醒级别最高）；接入设备点位与渐变图例，地图高度 620px；工具栏增加逐日 / 连续回放；详情增加生育期、地块提醒、日内范围；水位趋势带目标区间；关键指标表改为截至所选日期。
- 地块画像：按回放日期加载摘要、提醒与农事事件；新增生育进度图；水位趋势带目标区间与农事标记；"预警与建议"改为提醒历史（按类别计数），"地块备注"占位改为农事事件；摘要栏增加当前生育期；观测批次表截至回放日期；不再请求旧的 `/analysis/warnings`。

### 新增

- `services/plotProfileCharts.ts`（生育进度图）、`overviewCharts.buildWaterManagementOption`（水位 + 目标带 + 农事标记）；测试 `test:plot-profile-charts`（含生育期配色一致性校验）。
- `test:map-page` 新增 2 项：首次进入默认选中并共享给回放 store；回放日期与地图日期双向联动。

### 验证

- 前端 10 组服务测试（`test:map-page` 14 项）、类型检查与构建通过。
- 浏览器 1440×900：地图孪生页默认 07-22、田面水位、选中 A02，详情显示拔节孕穗期、1 条预警；从驾驶舱进入 A02 画像，生育进度显示预计抽穗 08-01、成熟 09-15，提醒历史截至 07-22 共 7 条，农事事件复水 12 次、排水 1 次，水位图显示目标带、晒田下探与复水标记。
- 已知：画像页水位图仍在原版式右侧窄栏，主宽度布局留到 WP12。

## 2026-11-06（WP6 驾驶舱一屏化与历史回放）

### 新增

- `stores/playback.ts`：回放日期、播放 / 暂停、1× / 2× / 4× 倍速、前后一天、回到默认日、选中地块，供各页共用。
- `api/twin.ts`：v2 接口请求；`fetchScenarioOverview`、`fetchPlotSummary` 支持日期，`fetchPlotSeries` 支持粒度。
- 组件 `GrowthStageTimeline`（对照田与选中地块生育期色带、农事标记、每日提醒密度、游标、点击 / 键盘切换日期、播放控制）、`PlotListRail`、`PlotInspector`。
- 服务 `services/playback.ts`、`services/overviewCharts.ts`（水位 + 目标带 + 田面线；气温 + 降水 + 17 °C 冷害线）及测试 `test:playback`、`test:overview-charts`。

### 修改

- 重写 `OverviewPage.vue`：1440×900 一屏，顶部状态条 + 左地块列表 + 中地图（色阶、设备、提醒高亮、图例、比例尺、着色指标切换）+ 右地块详情 + 底部时间轴与两图；默认选中提醒级别最高的地块；页面统一按已加载完成的日期展示，播放时丢弃过期响应。
- 后端地图提醒统计改为只计地块级提醒，冷害等场景级提醒不再让全场地块同时高亮（`test_api_v2` 同步）。

### 文档更新

- 同步 `docs/USER_MANUAL.md`（新版驾驶舱说明）、`docs/FRONTEND_GUIDE.md`、`docs/API.md`、`docs/NEXT_ACTION_TODO.md`、`docs/PROJECT_INVENTORY.md`。

### 验证

- 前端 9 组服务测试与构建通过；后端 `test_api_v2` 13 passed。
- 浏览器 1440×900：驾驶舱无页面滚动，8 个地块完整显示并按水位着色；从 07-22 播放到 07-30、08-03，地图、列表、详情、两图同步变化，07-25 显示 70 mm 暴雨；暂停后核对日期、列表值与详情值一致。375×812：无横向滚动，纵向堆叠。
- 已知：Cesium 卫星底图首次加载约需 10 秒，加载前地图为浅色兜底。

## 2026-11-06（WP4 视觉参数与公共组件、WP5 地图层）

### 修改

- 视觉参数按设计系统 v2 落地：卡片 / 面板圆角 12px、地图 14px、标签 6px，卡片轻阴影，稻穗金 `#c99a2e`，新增水体蓝 `--rf-water*` 与提示级 `--rf-status-info*`，次要 / 辅助文字加深以提高对比度，侧栏 200px。
- `utils/status.ts` 增加智能提醒级别与类别映射（提示 / 关注 / 预警 / 严重；水分 / 环境 / 生育期 / 设备 / 数据质量）。
- 地图地块填充只表达数值（后端色阶），质量问题改由描边表达；填充不透明度提高到 0.7。
- `CesiumMapPanel`：图层面板（地块边界、指标着色、设备点位、提醒高亮、区域边界、比例尺、半透明）；按相机计算的比例尺；设备点位（田间节点白点、气象站金色点，离线灰色并标注）；预警及以上提醒的地块按级别描边发光；地块标签显示"编号 + 当前值"；无图例插槽时自动渲染渐变图例；底图失败浅色兜底；页面重新可见时重绘，避免黑屏。

### 新增

- 组件 `ColorRampLegend`、`ReminderCard`；服务 `services/colorRamp.ts`（与后端同口径取色）、`services/mapOverlays.ts`（比例尺）。
- 测试 `test:color-ramp`、`test:map-overlays`；`test:map` 按新着色规则更新期望值。

### 验证

- 前端服务测试与 `vue-tsc -b` 通过；页面接入设备与图例在 WP6 / WP7，届时做浏览器截图验收。

## 2026-11-06（WP3 后端 API v2）

### 新增

- 新增 10 个接口：`/devices`、`/devices/{id}`、`/weather/series`、`/plots/{id}/growth-stages`、`/scenarios/{id}/timeline`、`/farm-events`、`/reminders`、`/reminders/rules`、`/reminders/{id}`、`/analysis/trend-compare`；结构见 `backend/app/schemas/twin_api.py`，路由 `backend/app/api/twin.py`（非 Mock 后端返回 501）。
- 新增 `services/color_scale.py`（连续色阶，田面水位 0 cm 为中性色）、`services/twin_queries.py`（公共查询与缓存）、`services/twin_endpoints.py`（新接口业务逻辑）。
- 新增 `backend/tests/test_api_v2.py`（13 项）。

### 修改

- `/overview` 支持 `date`，增加季节、默认日期、对照田生育期、设备在线数、活跃提醒统计。
- `/map/layers` 的 `fill_color` 改为按数值连续着色，图例返回 `min`、`max`、`color_stops`；地块属性增加日内最小 / 最大值、生育期、活跃提醒数与最高级别。
- `/plots/{id}/summary` 支持 `date` 回放口径，增加当前生育期与预计抽穗 / 成熟日期。
- `/plots/{id}/series` 支持 `granularity=hour`；点位增加 `value_min`、`value_max`、`observed_time`；田面水位返回目标带（与提醒规则同口径）。
- `/analysis/metric-compare` 增加 `scale_hint`。
- 前端 `src/types/api.ts` 同步全部新字段与新接口类型；页面未改。由于地图直接使用后端 `fill_color`，驾驶舱与地图页的地块已按水位深浅显示不同颜色。

### 文档更新

- 重写 `docs/API.md` 为已实现契约；同步 `docs/METRIC_DICTIONARY.md`、`docs/DATA_MODEL.md`、`docs/BACKEND_GUIDE.md`、`docs/NEXT_ACTION_TODO.md`、`docs/PROJECT_INVENTORY.md`。

### 验证

- 后端 `pytest backend\tests`：73 passed。
- 前端五组服务测试通过，`npm --prefix frontend run build` 通过。
- 浏览器（1440×900）：驾驶舱地图 07-22 按水位着色，B02 最深、A02 最浅。

## 2026-11-06（WP2 智能提醒规则引擎）

### 新增

- 新增 `backend/app/services/reminder_rules.py`：水分 W01 – W04、环境 E01 – E03、生育期 G01 – G02、设备 D01 – D02、数据质量 Q01 – Q03 共 14 条规则，阈值集中配置并写明依据。
- 新增 `backend/app/services/reminders.py`：按指标字典分阶段目标 + 农事记录（晒田、断水、深水护胎）独立推算目标区间；连续超限按小时合并为一条提醒，带触发 / 解除时间、触发值、阈值、生育期与证据（读数 ID、批次、来源或质量问题 ID）；环境类为场景级并列出受影响地块，冷害提醒点名未深水护胎的地块；`reminders_active_on(day)` 提供回放口径。
- 数据模型新增 `ReminderRule`、`Reminder`、`ReminderEvidence`（`Reminder` 含 `affected_plot_ids`）。
- 新增 `backend/tests/test_reminders.py`（14 项）：合成读数覆盖 W01 – W04 命中 / 不命中与级别升级、异常值不触发；Mock 场景中各性格的命中；对照田只收到生育期提示；证据可回查、文案以"需结合田间实际确认。"结尾且不含处方词。

### 修改

- A02 的慢复水（18 h）改为只发生在 7 月 1 日至 8 月 14 日渗漏期间，避免 5–6 月产生无关提醒。
- 深水护胎农事事件补上结束时间。
- 默认回放日期由 2025-07-20 调整为 2025-07-22：冷害提醒未解除、A02 跌破下限、B02 深水排不掉、B03 生育落后，活跃 4 条覆盖三类；该日水位 4.0 – 14.7 cm，地图差异更明显。

### 文档更新

- 同步 `docs/IMPORT_GUIDE.md`（规则口径、目标区间推算方式、实测规模与回放口径）、`docs/DATA_MODEL.md`、`docs/API.md`、`docs/DESIGN_SYSTEM.md`、`docs/FRONTEND_GUIDE.md`、`docs/BACKEND_GUIDE.md`、`docs/NEXT_ACTION_TODO.md`、`docs/PROJECT_INVENTORY.md`。

### 验证

- 后端 `pytest backend\tests`：60 passed。全季 33 条提醒；当前 Mock 中 W02、E02、E03、D02 无命中，由合成数据测试覆盖。
- 未改前端，未运行前端测试与构建。

## 2026-11-06（WP1 Mock 数据 v2）

### 新增

- 新增 `backend/app/services/mock/` Mock v2 生成器：吉林松原前郭灌区一带水田上的 8 个旋转矩形地块（在卫星底图上贴合田埂核验）、8 个田间节点 + 1 个气象站、2025-05-20 至 09-30 小时级气温 / 湿度 / 降水、简化水量平衡与管理者行为（复水、排水、晒田、深水护胎、断水）、有效积温生育期估计、长势与调查 / 化验指标、农事事件、注入的离线 / 毛刺 / 漂移质量问题；固定随机种子，进程内缓存。
- 8 个地块"性格"落地：A01 对照、A02 7 月田埂渗漏且未深水护胎、A03 节点离线 56 h、A04 长势领先、B01 水位毛刺、B02 排水不畅、B03 晚插 5 天、B04 水温漂移。
- 新增 `backend/app/services/aggregation.py`：小时 → 日聚合，异常值不进数值、质量标记取最严重；气象指标按地块展开。
- 数据模型新增 `DailyMetricValue`、`Device`、`GeoPoint`、`GrowthStageRecord`、`FarmEvent`；`MetricObservation` 改为带时区时间并增加 `device_id`；`QualityFlag` 增加 `drift`。
- 新增 `backend/tests/test_mock_data_v2.py`（24 项），断言选址、农时、地块性格、数据治理与确定性。

### 修改

- 指标字典替换为 v2 的 18 个指标，默认指标改为 `water_level`，删除 `maturity_prediction`。
- `MvpDataStore` 改用 Mock v2 日聚合；场景默认日期 2025-07-20，概览、指标对比默认该日；质量问题按连续时段合并为 6 条。
- 删除旧 `backend/app/services/demo_data.py`。
- 前端最小兼容：`drift` 按"预警"显示；地图页默认指标改为田面水位；画像页面积、品种、插秧日期改读 API，删除写死的播种 / 成熟 / 创建时间，指标快照按 v2 排序；预警页去掉按指标编码臆测的文案（pH 偏高、氮偏低等），改按缺失 / 突变 / 漂移描述。

### 文档更新

- 同步 `docs/IMPORT_GUIDE.md`（实现位置、选址坐标、降水过程、管理参数、性格表现）、`docs/METRIC_DICTIONARY.md`、`docs/DATA_MODEL.md`、`docs/API.md`、`docs/BACKEND_GUIDE.md`、`docs/FRONTEND_GUIDE.md`、`docs/REALIGNMENT_2026-11.md`、`docs/NEXT_ACTION_TODO.md`、`docs/PROJECT_INVENTORY.md`。

### 验证

- 后端 `pytest backend\tests`：46 passed。
- 前端 `test:overview`、`test:page-linkage`、`test:twin-analysis`、`test:map`、`test:map-page` 全部通过；`npm --prefix frontend run build` 通过（保留 Cesium 大 chunk 提示）。
- 浏览器（内置浏览器，1440×900）：驾驶舱地图上 8 个地块落在水田并贴合田埂，默认田面水位 / 2025-07-20；地块画像显示 v2 指标、API 品种与插秧日期。地图仍按质量标记单色填充，色阶留给 WP3 / WP5。

## 2026-11-06

### 文档更新（项目纠偏）

- 新增 `docs/REALIGNMENT_2026-11.md`：记录 2026-11-05 浏览器实测发现的偏离（指标以养分为主、没有水位与气象、生育期和设备被删除、地块坐标在城市建成区、地图按质量标记单色填充、模拟数据差异过小、驾驶舱需滚动等）、根本原因，以及用户确认的决定：项目为大创兼毕设，按研究报告定位为"面向稻田水分管理与生育期识别的数字孪生平台"，先 Mock 后接真实传感器，只做智能提醒不做自动控制。
- 重写 `docs/PROJECT_PLAN.md`：四层孪生、数据阶段 A/B/C、第一阶段 P0/P1/P2 范围、六页新定位、成功标准（历史回放 + 提醒、实时演示两个答辩场景）。
- 重写 `AGENTS.md`、`README.md` 与项目 Codex skill：更新定位、边界、数据来源原则和智能提醒边界；新增"展示什么就先有什么数据，禁止前端写死、禁止因后端缺数据而删展示"规则；报告导出改为第一阶段前端功能。
- 重写 `docs/METRIC_DICTIONARY.md`：v2 核心指标改为水位、水温、土温、气温、湿度、降水、长势；株高、LAI、SPAD 为辅助；新增有效积温派生指标；养分类降级为低频化验；删除 `maturity_prediction`。
- 重写 `docs/DATA_MODEL.md`：新增 `Device`、`GrowthStageRecord`、`FarmEvent`、`ReminderRule`、`Reminder`，扩展场景、地块、指标、观测（时间精度到时、增加设备编号）和质量问题。
- 重写 `docs/IMPORT_GUIDE.md` 为 Mock 数据与提醒规则指南：水田选址规则、寒地粳稻农时与分阶段水位目标、气象与水量平衡生成、8 个地块"性格"、设备与农事事件、W/E/G/D/Q 五类 16 条提醒规则、预期规模、阶段 B 待确认事项。
- 重写 `docs/API.md`：区分当前已实现与 v2 规划接口（设备、气象、生育期、时间轴、农事事件、提醒、趋势对比、连续色阶图例等）。
- 重写 `docs/ARCHITECTURE.md`（五层架构与四层孪生落点）、`docs/DESIGN_SYSTEM.md`（v2 参数、色阶、六页布局、地图、时间轴与回放、报告导出、数据真实性规则）、`docs/FRONTEND_GUIDE.md`、`docs/BACKEND_GUIDE.md`、`docs/DEPLOYMENT.md`。
- 重写 `docs/NEXT_ACTION_TODO.md` 为 WP0 – WP16 工作包，含验收标准与可复制提示词；重写 `docs/DEMO_SCRIPT.md` 为 v2 目标脚本、`docs/RELEASE_CHECKLIST.md` 为 v2 核对清单、`docs/PROJECT_INVENTORY.md` 为现状与差距；`docs/USER_MANUAL.md` 顶部注明描述的是旧版页面。
- 更新 `docs/CLAUDE_WORKFLOW.md`、`docs/CODEX_WORKFLOW.md` 的定位、确认事项与文档同步表。
- 历史设计规格（`docs/superpowers/`）保持原样，仅作参考。

### 验证

- 纯文档改动，未修改代码、配置、依赖或运行时行为，未运行后端与前端测试。
- 2026-11-05 已用 Claude 内置浏览器实际打开六页并截图核对，确认此前"管理员策略拦截 localhost"的限制已解除；本次纠偏中的偏离清单基于该次实测。

## 2026-09-06

### 修复

- 地图孪生切换指标或日期后强制刷新选中地块属性和趋势，避免路由地块编号未变时提前返回、显示旧值。
- 搜索、区域筛选排除选中地块时同步清空详情、趋势和 URL 选择；清除及路由取消选择在图层加载期间仍有效。
- 清除选择立即结束详情加载；刷新图层、切换地块、请求失败和卸载时丢弃过期详情响应，避免旧数据回填或归属错误。图层请求失败时清空旧图层。
- 右侧批次和来源使用所选日期地图属性；关键指标表明确标注最新快照，详情长 ID 允许换行。
- 移除 Cesium 公共地图组件中写死的“100 m”比例尺及相关样式，保留现有缩放工具。

### 文档更新

- 同步前端指南、设计系统和用户手册；新增浏览器策略校验恢复后可用的 Playwright CLI 截图操作说明，覆盖桌面与手机尺寸，临时截图保存在仓库外。
- 本轮未变更数据字段、API、技术栈或页面目录结构。

### 验证

- 新增 `test:map-page`：编译并执行真实页面 setup，使用 Vue watcher 和受控 API/路由替身进行 12 项异步状态回归，全部通过。修改前首批 8 项中 7 项失败，复现已报告问题及相关失败状态。
- `test:map`、`test:page-linkage`、TypeScript 检查与 Vite 构建通过；保留已有大 chunk 和 VueUse PURE 注释提示。
- 未改动后端，本轮未重复运行后端测试。未执行真实浏览器/截图验收：此前浏览器明确拒绝访问 localhost，管理员策略校验尚未恢复；不得使用其他通道绕过。

## 2026-09-05

### 修改

- 延续用户确认的 Tailwind CSS + shadcn-vue 页面效果重构：统一窄导航、56px 工作空间顶栏、页面主标题、灰绿配色、轻量统计带、白色图表/表格/详情面板；手机增加六页导航抽屉。
- 重写场景驾驶舱，收敛为 API 场景统计、有效的指标/日期/区域筛选、地图、可追溯地块详情、地块查找、趋势和最近质量预警。移除固定传感器装饰、无效按钮、虚拟农事计划、伪造面积/健康涨幅以及未接入指标占位。
- 首页历史日期不再展示未来时序，缺失点保留为断点，零值正常显示；切换区域/搜索时只保留可见地块，空结果清空旧详情，过期响应不能覆盖新选择。
- 地图页将筛选从画布浮层移到独立工具带，保留 Cesium 和原 API/路由联动；去掉地图装饰渐变，统一定位/缩放工具位置。
- 地块画像统一字体和摘要布局；指标对比/预警分析改为轻量统计带；系统说明移除装饰场景，保留数据、边界和文档抽屉。
- workbench 同名布局组件转发至 base，CommandBar 复用 PageContainer，StatusBadge 与 StatusTag 统一状态来源；保持目录及已有调用入口，不批量删除文件。

### 文档更新

- 新增 `docs/PROJECT_INVENTORY.md`，按入口、组件、服务、后端、测试、历史素材与占位目录整理文件用途和剩余事项。
- 重写当前设计系统和前端指南，更新 README、AGENTS、协作流程、架构图、用户手册、待办与发布状态；项目 skill 同步已获用户确认的 Tailwind/shadcn 基线。
- 保留历史设计稿，新增本轮布局概念图；明确图中生成数据不是业务数据，不将概念图作为运行截图。
- 当前分支记录同步为本次核对的 `main` 快照；未修改分支/推送策略，未 push 或创建 PR。

### 验证

- 前端四组 Node 服务测试通过，补充历史日期裁剪、缺失/零值、区域变更和空图层选择的测试。
- TypeScript 检查与 Vite 构建通过，保留 Cesium 大 chunk 和 VueUse PURE 注释提示。
- 本轮后端 API、schema 与数据生成未改动；上一轮本会话运行的后端测试为 19 passed，本轮不将其写为新增后端能力验收。
- 浏览器未通过：内置浏览器无法验证管理员策略，拒绝访问 `http://127.0.0.1:5173/overview`；未切换通道绕过。桌面/窄屏截图、控制台、真实点击与视觉效果均待验收。本轮不能标为视觉重构最终完成。


## 2026-06-15

### 修改

- 第七轮视觉重构：将 `/overview` 场景驾驶舱从卡片式看板进一步收敛为 GIS 数字孪生科研工作台，新增紧凑 metric strip，提升地图首屏高度，左侧地块 / 图层 rail 改为地图内半透明浮层，右侧地块 inspector 和底部 analysis dock 降低白卡片感。
- 将 `/map-twin` 的指标、日期、区域、搜索、刷新、定位和清除选择控件迁移到地图顶部 command overlay，移除地图外部传统白色标题栏，地图主舞台桌面端高度提升到 700px，右侧详情改为轻分隔 inspector，趋势与筛选摘要改为底部分析 dock。
- 小范围优化 `/warnings`：预警地图不再显示传统卡片标题栏，地图高度提升并成为风险诊断区主视觉；预警类型环图颜色收敛为低饱和青绿、状态绿和关注黄，最新预警列表降低卡片感。
- 收敛通用工作台视觉容器：`CommandBar`、`TwinMapPanel`、`InspectorPanel`、`DataPanel`、`ChartCard`、`DataTable` 和 `CesiumMapPanel` 减少重阴影、过大圆角、灰底白盒和默认表格边框，补齐 `--rf-primary-line` 视觉 token。
- 修复 `/warnings` 预警地块分布地图在桌面截图中下半部分露出深绿色兜底层的问题：`CesiumMapPanel` 现在显式同步地图画布高度，并在容器尺寸变化、图层重绘和高度参数变化时触发 Cesium viewer resize，保持图例、缩放按钮和地块点击逻辑不变。
- 第六轮 Tailwind/shadcn 视觉验收精修：移动端保留全局顶部栏，避免侧栏隐藏后页面缺少标题、预警入口和文档入口；主内容区桌面端 padding 小幅增加，保持 App Shell 层级统一。
- 优化 `/overview` 窄屏布局顺序，地图工作区优先展示，地块 rail 与右侧 inspector 后置，确保场景驾驶舱继续以地图为核心视觉对象。
- 优化 `/map-twin` 顶部筛选控件在窄屏下的换行和宽度，降低 Select、日期、区域、搜索和刷新按钮挤压风险。
- 收敛地块画像与预警分析的建议文案，使用“历史趋势、观测批次、田间管理记录、持续关注、复核”等谨慎表达，避免被理解为具体农艺处方。
- 第五轮 Ant Design Vue 迁移收尾：从 `frontend/package.json` 删除 `ant-design-vue` 依赖，并通过 npm 同步清理 `frontend/package-lock.json` 中的 `ant-design-vue` 与传递依赖 `@ant-design/icons-vue` 记录。
- 确认 `frontend/vite.config.ts`、`frontend/src/main.ts`、`frontend/src/App.vue` 与 `frontend/src/styles/global.css` 不再包含 AntD 导入、样式、主题配置、Provider 或 `vendor-antd` 手动分包，当前 UI 基线收敛为 Tailwind CSS + shadcn-vue + lucide-vue-next。
- 第四轮全局 Ant Design Vue 退场前置清理：移除 `frontend/src/main.ts` 中的 AntD 全局注册链和 `ant-design-vue/dist/reset.css`，保留 Pinia、Router 与项目 `global.css`，确保应用仍按原结构挂载。
- 移除 `frontend/src/App.vue` 中的 `ConfigProvider`、中文 locale 和 `themeConfig` 引用，保持 `router-view` 路由出口结构不变。
- 删除无人引用的 `frontend/src/styles/theme.ts`，并移除 `frontend/vite.config.ts` 中的 `vendor-antd` 手动分包，不改动 Cesium 资源插件和其它构建配置。
- 将 `CesiumMapPanel.vue`、`PlotDetailPage.vue`、`MetricComparePage.vue`、`WarningAnalysisPage.vue` 和 `SystemDocsPage.vue` 的 `@ant-design/icons-vue` 图标导入迁移为 `lucide-vue-next`，保持按钮、提示入口、文档入口、地图入口、预警入口和页面结构不变。
- `frontend/src/styles/global.css` 当前已无 `.ant-*` 兼容样式残留，本轮继续保留 `--rf-*` token、base 样式和 Tailwind 相关样式，不新增页面级硬编码状态色。
- 本轮按约束不删除 `package.json` / lockfile 中的 `ant-design-vue` 依赖，依赖删除放到下一轮扫描确认并经用户确认后执行。
- 第三轮页面级 Ant Design Vue 迁移：将 `SystemDocsPage.vue` 中的数据模式标签、文档入口按钮和文档抽屉替换为 shadcn-vue `Badge`、`Button`、`Sheet`，保留系统说明页内容结构、项目边界说明和标准化 API 数据读取逻辑。
- 将地图趋势组件 `src/components/map/PlotTrendChart.vue` 的 AntD skeleton 替换为项目 `LoadingState`，保持图表 props、ECharts option、tooltip 和趋势数据转换逻辑不变；用户指定的 `src/components/base/PlotTrendChart.vue` 在当前仓库中不存在。
- 将 `PlotDetailPage.vue` 中的页面按钮、趋势指标选择和时间范围分段控件替换为 shadcn-vue `Button`、项目 `SelectControl` 与 `ToggleGroup`，保持地块画像数据结构、11 项指标快照、趋势、观测批次、预警建议和地图定位逻辑不变。
- 将 `MetricComparePage.vue` 中的查询/重置按钮、状态提示和表格操作按钮替换为 shadcn-vue `Button` 与 `Alert`，保持指标对比 API、前端聚合、排行图、状态分布和页面跳转逻辑不变。
- 将 `WarningAnalysisPage.vue` 中的查询/重置按钮、查看更多按钮、长文本 Tooltip 和表格操作按钮替换为 shadcn-vue `Button` 与 `Tooltip`，保持预警语义、地图联动、筛选、表格高亮和路由跳转逻辑不变。
- 移除 `global.css` 中旧 AntD 控件兼容样式；继续保留 `ant-design-vue` 依赖、`main.ts` 全局注册、`App.vue` ConfigProvider、`styles/theme.ts` 主题配置和 `vendor-antd` 分包。
- 第二轮迁移聚焦 `src/components/base` 基础组件：增强 `DataTable` 的 `scroll.x` / `scroll.y` 支持，保持分页下 `rowClassName`、`bodyCell`、`customRender`、`customCell` 的全量数据下标兼容。
- 将 `FilterBar` 的 slotted 筛选字段和操作区样式收敛到组件内部，使用 Tailwind 与 `--rf-*` token 组织紧凑布局，不依赖 Ant Design Vue Form、Select、DatePicker DOM。
- 将 `ChartCard`、`StatCard` 改为组合 shadcn-vue `Card` 源码组件，保留原有 props、业务数据和页面调用方式，KPI 数字继续使用清晰加粗字重。
- 补齐前端设计 token：在 `global.css` 中落地 `--rf-status-normal`、`--rf-status-watch`、`--rf-status-warning`、`--rf-status-critical`、`--rf-status-empty` 及对应背景、描边变量，并在 Tailwind 配置中暴露 `status.*` 和补充 `rice.dark`、`rice.deep` 语义色。
- 新增 shadcn-vue 源码组件 `alert` 与 `toggle-group`，保留为 `src/components/ui` 原子组件；`toggle-group` 依赖同目录 `toggle` 源码组件，未批量新增后续页面暂不需要的组件。
- 将 `StatusTag` 与 `MetricValueTag` 调整为统一读取 `src/utils/status.ts` 的状态 token 映射，前端展示固定收敛为正常、关注、预警、严重、无数据。
- 新增 `src/components/base/AppShell.vue` 并让 `MainLayout` 切换到 `base` 组件边界；迁移期暂不删除 `src/components/workbench`，不改写 `/overview` 与 `/map-twin` 页面结构。
- 将 `AppHeader`、`AppSidebar`、`PageContainer`、`StatCard`、`ChartCard`、`StatusTag`、`MetricValueTag`、`FilterBar`、`EmptyState`、`LoadingState` 等基础组件迁移为 Tailwind CSS + shadcn-vue 风格实现。
- 将 `MetricSelector`、`DateSelector`、`RegionSelector` 改为不依赖 Ant Design Vue 的基础筛选控件，并新增 `SelectControl`、`DateRangeSelector` 供筛选区复用。
- 将 `DataTable` 从 Ant Design Vue `a-table` 迁移为基于 shadcn-vue table 源码组件和项目自定义分页/横向滚动的实现，保留 `columns`、`dataSource`、`rowKey`、`rowClassName`、`pagination`、`scroll` 和 `bodyCell` slot 兼容。
- 新增 `src/types/table.ts` 项目表格类型，页面表格列定义不再从 `ant-design-vue` 导入 `TableColumnsType`。
- 移除全局样式中针对 Ant Design Vue table 的覆盖，保留按钮、选择器、日期等迁移期仍被业务页面使用的 `.ant-*` 兼容样式。

### 文档更新

- 更新 `docs/DESIGN_SYSTEM.md` 与 `docs/FRONTEND_GUIDE.md`，记录第七轮 GIS 数字孪生科研工作台视觉基线、地图 command overlay、metric strip、inspector、analysis dock、预警地图和低饱和状态色规则。
- 更新 `docs/DESIGN_SYSTEM.md` 与 `docs/FRONTEND_GUIDE.md`，将第六轮视觉基线明确为地图核心的场景驾驶舱、移动端保留顶部栏、谨慎建议文案和 Tailwind/shadcn 精修范围。
- 更新 `docs/DESIGN_SYSTEM.md` 与 `docs/FRONTEND_GUIDE.md`，明确 Ant Design Vue 与 `@ant-design/icons-vue` 已从前端依赖树移除，后续不得重新引入 AntD 或新的 UI 库。
- 更新 `docs/DESIGN_SYSTEM.md` 与 `docs/FRONTEND_GUIDE.md`，记录第四轮已完成运行时 AntD 入口清理、图标迁移和依赖暂留边界。
- 更新 `docs/DESIGN_SYSTEM.md` 与 `docs/FRONTEND_GUIDE.md`，记录第三轮页面级迁移结果、仍保留的全局 AntD 入口和依赖边界，以及页面后续不得新增 `<a-*>` 控件的约束。
- 统一前端 UI 迁移方向：目标前端栈调整为 Vue 3 + TypeScript + Vite + Tailwind CSS + shadcn-vue + Reka UI + ECharts + CesiumJS + Axios，并明确 Vue Router 与 Pinia 继续保留。
- 明确 Ant Design Vue 为待移除旧依赖，在运行时代码仍有引用前不删除依赖、全局注册、主题配置和 `vendor-antd` 分包。
- 更新组件迁移策略：`src/components/ui` 存放 shadcn-vue 源码组件，`src/components/base` 存放项目语义组件，页面优先使用 `base` 组件，不直接散落大量 `ui` 原子组件。
- 明确本轮迁移不修改后端 API、数据模型、模拟数据生成逻辑，不恢复 Excel、GeoJSON、PDF、图片导入，不扩大 `/overview`、`/map-twin`、`/plot-detail/:plotId?`、`/metric-compare`、`/warnings`、`/system-docs` 六页闭环。
- 更新设计系统和前端指南，补充基础组件迁移完成状态、`DataTable` 兼容策略、`FilterBar` 不依赖 AntD DOM 样式的规则，以及下一轮业务页面 AntD 标签迁移方向。
- 更新设计系统和前端指南，明确 `base/AppShell` 是当前主布局边界，`workbench` 为迁移期遗留目录；明确 `src/components/ui` 当前补齐 `alert`、`toggle-group`，状态展示统一通过 `--rf-status-*` token 与 `src/utils/status.ts` 映射。
- 更新设计系统和前端指南，补充第二轮 base 组件迁移口径：`DataTable`、`FilterBar`、`ChartCard`、`StatCard` 已按 Tailwind CSS + shadcn-vue / token 方式收敛；页面内 AntD 标签仍属于迁移期遗留，后续按页面逐步替换。

### 验证

- 已执行第七轮 AntD 残留扫描：`rg "ant-design-vue|@ant-design/icons-vue|<a-|</a-|\\.ant-|ConfigProvider|themeConfig|vendor-antd|styles/theme" frontend`，无命中。
- 已执行第七轮 merge conflict 标记扫描，覆盖 `docs` 与 `frontend`，无命中。
- 已通过第七轮指定验证：`npm --prefix frontend run test:overview`、`npm --prefix frontend run test:page-linkage`、`npm --prefix frontend run test:twin-analysis`、`npm --prefix frontend run test:map`、`npm --prefix frontend run build`。
- 第七轮浏览器渲染检查未完成：in-app Browser 企业网络策略拦截 `http://127.0.0.1:5173` 访问，并明确要求不得通过其它浏览器通道绕过；命令级检查此前确认本地前端与后端服务可通过 HTTP 返回 200。
- 已通过 `/warnings` 预警地图尺寸修复验证：`npm --prefix frontend run test:twin-analysis`、`npm --prefix frontend run test:map`、`npm --prefix frontend run build`、AntD 残留扫描和冲突标记扫描。
- 已执行第六轮 AntD 残留扫描，无命中，确认前端未重新引入 Ant Design Vue、图标包、`<a-*>`、`.ant-*`、Provider、主题配置或 `vendor-antd` 分包。
- 已执行文档与前端冲突标记扫描，无命中，未发现 merge conflict 标记。
- 已通过：`npm --prefix frontend run test:overview`。
- 已通过：`npm --prefix frontend run test:page-linkage`。
- 已通过：`npm --prefix frontend run test:twin-analysis`。
- 已通过：`npm --prefix frontend run test:map`。
- 已通过：`npm --prefix frontend run build`（仍存在既有 VueUse PURE 注释提示与 Cesium 大 chunk 警告）。
- 浏览器截图验收未完成：in-app Browser 企业网络策略拦截 `http://127.0.0.1:5173` 访问；按工具安全规则未改用其它浏览器自动化通道绕过。命令级检查确认本地后端 `http://127.0.0.1:8000/api/health` 与前端 `http://127.0.0.1:5173/overview` 可通过 `Invoke-WebRequest` 返回 200。
- 已执行：`rg "ant-design-vue|@ant-design/icons-vue|<a-|</a-|\\.ant-|ConfigProvider|themeConfig|vendor-antd|styles/theme" frontend`，无命中，确认前端依赖记录、运行时代码、图标包、`<a-*>`、`.ant-*`、Provider、主题配置和 `vendor-antd` 分包均无残留。
- 已执行文档与前端冲突标记扫描，无命中，未发现 merge conflict 标记。
- 已通过：`npm --prefix frontend run test:overview`。
- 已通过：`npm --prefix frontend run test:page-linkage`。
- 已通过：`npm --prefix frontend run test:twin-analysis`。
- 已通过：`npm --prefix frontend run test:map`。
- 已通过：`npm --prefix frontend run build`（仍存在既有 VueUse PURE 注释提示与 Cesium 大 chunk 警告）。
- 已执行：`npm --prefix frontend ls ant-design-vue @ant-design/icons-vue --depth=0`，输出为空依赖树，确认二者未安装；npm 因目标包不存在返回非零码。
- 浏览器冒烟检查未完成：in-app Browser 企业网络策略拦截 `http://127.0.0.1:5173` 访问；按工具安全规则未改用其它浏览器自动化通道绕过。命令级检查已确认本地后端 `http://127.0.0.1:8000/api/health` 与前端 `http://127.0.0.1:5173/overview` 可通过 `Invoke-WebRequest` 返回 200。
- 第四轮时已执行：`rg "ant-design-vue|@ant-design/icons-vue|<a-|</a-|\\.ant-|ConfigProvider|themeConfig|vendor-antd|styles/theme" frontend`，当时已确认运行时代码、图标包、`<a-*>`、`.ant-*`、Provider、主题配置和 `vendor-antd` 分包均无残留；依赖记录已在第五轮删除。
- 已执行文档与前端冲突标记扫描，未发现 merge conflict 标记。
- 已通过：`npm --prefix frontend run test:overview`。
- 已通过：`npm --prefix frontend run test:page-linkage`。
- 已通过：`npm --prefix frontend run test:twin-analysis`。
- 已通过：`npm --prefix frontend run test:map`。
- 已通过：`npm --prefix frontend run build`（仍存在既有 VueUse PURE 注释提示与 Cesium 大 chunk 警告）。
- 已通过 Playwright 浏览器冒烟检查：覆盖 `/overview`、`/map-twin`、`/plot-detail/demo-ricefield-2025-A04`、`/metric-compare`、`/warnings`、`/system-docs` 的桌面 1440x980 与移动 390x844 视口；确认无白屏、无关键控制台错误、地图 canvas 正常、图表正常、表格横向滚动存在、Select / Toggle / Sheet / Button 可用，地块画像定位地图和指标对比查看画像跳转正常。
- 已执行：`npx shadcn-vue@latest info --json` 与 `npx shadcn-vue@latest docs button badge select sheet skeleton toggle-group`，确认当前项目 shadcn-vue 配置和组件用法。
- 已执行：`rg "ant-design-vue|<a-|</a-|\\.ant-|ConfigProvider|themeConfig|vendor-antd" frontend`，确认页面级 `<a-*>` 与 `.ant-*` 样式残留已清理，剩余项仅为本轮要求保留的依赖、全局入口、主题配置和 `vendor-antd` 分包。
- 已执行文档与前端冲突标记扫描，未发现 merge conflict 标记。
- 已通过：`npm --prefix frontend run test:overview`。
- 已通过：`npm --prefix frontend run test:page-linkage`。
- 已通过：`npm --prefix frontend run test:twin-analysis`。
- 已通过：`npm --prefix frontend run test:map`。
- 已通过：`npm --prefix frontend run build`（仍存在既有 Cesium/Ant Design Vue 大 chunk 警告）。
- 已执行：`git status --short --branch`。
- 已执行：`rg "ant-design-vue|<a-|</a-|\\.ant-|ConfigProvider|themeConfig|vendor-antd" frontend`，确认 AntD 仍有运行时代码引用，本轮未删除依赖。
- 已执行文档与前端冲突标记扫描，未发现 merge conflict 标记。
- 已通过：`npm --prefix frontend run test:overview`。
- 已通过：`npm --prefix frontend run test:page-linkage`。
- 已通过：`npm --prefix frontend run test:twin-analysis`。
- 已通过：`npm --prefix frontend run test:map`。
- 已通过：`npm --prefix frontend run build`（仍存在既有 Cesium/Ant Design Vue 大 chunk 警告）。

## 2026-06-08

### 新增

- 新增 `.codex/skills/ricefield-insight-platform/SKILL.md` 项目专用 Codex skill，固化稻田智研平台 MVP 边界、数据治理、文档同步、验证和提交要求。
- 新增 `.codex/skills/ricefield-insight-platform/agents/openai.yaml`，为项目专用 skill 提供 Codex UI 元数据。
- 新增 `docs/superpowers/specs/2026-06-08-tailwind-shadcn-vue-frontend-redesign-design.md`，沉淀前端整体重构设计。
- 新增 `docs/superpowers/plans/2026-06-08-tailwind-shadcn-vue-frontend-redesign.md`，拆解 Tailwind CSS + shadcn-vue 前端迁移实施计划。
- 新增 Tailwind 工作台外壳组件 `AppShell`、`AppSidebar`、`CommandBar` 和统一导出入口，为后续六页逐步迁移提供基础布局。
- 新增工作台数据组件 `StatusBadge`、`MetricValue`、`DataPanel`，统一状态标签、指标数值和分析面板的非 AntD 表达方式。
- 新增工作台包装组件 `InspectorPanel` 和 `TwinMapPanel`，用于承载地图主画布与右侧对象详情。

### 修改

- 明确下一轮前端优化方向调整为 Tailwind CSS + shadcn-vue 源码组件体系，计划完全移除 Ant Design Vue。
- 明确六页统一重构路线：先统一 App Shell 和组件系统，再逐页重构场景驾驶舱、Cesium 地图孪生、地块画像、指标对比、预警分析和系统说明。
- 将主布局切换到新的 Tailwind 工作台外壳，保留 Ant Design Vue 全局注册，确保未迁移页面在分阶段迁移期间继续可用。
- 将场景驾驶舱和 Cesium 地图孪生页迁移到新的 CommandBar、地图主画布、右侧 Inspector 和工作台数据组件结构。
- 移除场景驾驶舱和 Cesium 地图孪生页内的直接 Ant Design Vue 标签、AntD 表格和 AntD 类型依赖，保留 Cesium 地图内核与现有数据服务契约。
- 补充地图分析服务 `findFeatureByPlotId` 工具函数，支持迁移后的地图页根据路由或选中地块恢复 Feature 状态。

### 验证

- 已通过：`backend\.venv\Scripts\python.exe C:\Users\Monso\.codex\skills\.system\skill-creator\scripts\quick_validate.py .\.codex\skills\ricefield-insight-platform`。
- 本次仅更新项目专用 Codex skill、`.gitignore`、设计规格、实施计划和变更记录，未修改业务代码，未运行前后端测试。
- 已通过：`npm --prefix frontend run build`。
- 已通过：`npm --prefix frontend run test:overview`。
- 已通过：`npm --prefix frontend run test:map`。
- 已通过 Playwright CLI 基本打开验证：`/overview` 与 `/map-twin?plotId=demo-ricefield-2025-A01` 可访问；仅存在既有 `favicon.ico` 404。
- 构建仍存在 Cesium 和 Ant Design Vue 相关大 chunk 警告，属于既有体积问题，后续页面迁移和 AntD 移除阶段再处理。

## 2026-05-27

### 新增

- 新增 `docs/DEMO_SCRIPT.md`，补充 3 分钟演示脚本，按演示目标、准备工作、页面顺序、讲解词、点击动作、预期画面和注意事项组织。
- 新增 `docs/RELEASE_CHECKLIST.md`，整理第一阶段发布范围、已完成能力、不做事项、演示路径、验证命令、数据合规检查、已知风险和进入第二阶段前置条件。

### 修改

- 优化 `场景驾驶舱` 首页信息层级：将孪生健康度、待核查预警数量、最近观测日期和地图/预警入口整合到横幅右侧判断区，避免健康度与普通 KPI 平铺竞争。
- 将首页横幅下方 KPI 收敛为地块数量、指标数量、预警数量和观测天数 4 个支撑指标，降低首屏噪声，让用户先判断状态再进入地图或预警分析。
- 优化关键指标概览卡片的内边距、状态色边和辅助说明，提升作物长势、叶绿素、氮、pH、叶面积指数的可读性。
- 统一基础排版细节，补充全局字体、字号和行高基线，移除 `StatCard` 数字负字距，改善卡片文字与边框距离。
- 梳理当前 git 分支和最近提交记录，确认实际开发仍在 `claude/digital-twin-dev` 上推进，且本地分支相对远端已有连续文档与六页回归提交。
- 修正 `README.md`、`docs/CLAUDE_WORKFLOW.md`、`docs/CODEX_WORKFLOW.md` 和 `AGENTS.md` 中“Claude 优先 / Codex 暂停使用”的过时表述，改为 Claude 与 Codex 都可基于当前活跃分支继续协作。
- 明确当前分支使用方式：默认继续使用当前活跃分支，不因工具名称另起分支；切换基准分支、push、创建 PR、回退历史或强制推送前必须先确认。
- 修复 `指标对比` 页面未注册 Ant Design Vue `Alert` 组件导致的控制台警告。
- 优化 `Cesium 地图孪生` 移动端地图浮层布局，压缩筛选条并下移地图工具按钮，避免工具按钮遮挡查询、重置和区域筛选控件。

### 文档更新

- 更新 `README.md` 开发协作说明，将 Claude/Codex 文档入口改为协作注意事项，并补充分支、提交、文档同步和确认要求。
- 重写 `docs/CLAUDE_WORKFLOW.md`，保留 Claude 参与时的检查清单、禁止事项、验证命令、文档同步、提交和最终回复要求。
- 重写 `docs/CODEX_WORKFLOW.md`，明确 Codex 当前可用，并补充分支检查、开发顺序、确认点、验证命令、文档同步和提交要求。
- 更新 `AGENTS.md`，新增当前协作流程，明确当前主线分支、提交要求、禁止未经授权 push/PR/改写历史，以及流程类文档同步范围。
- 更新 `README.md` 文档入口，加入 `docs/DEMO_SCRIPT.md`。
- 更新 `README.md` 文档入口，加入 `docs/RELEASE_CHECKLIST.md`。
- 演示脚本明确第一阶段只使用后端程序生成的模拟数据，不展示真实客户数据，不引入 Excel、GeoJSON、PDF、图片导入主线。
- 发布检查清单明确第一阶段只发布模拟数据驱动的六页 MVP，不把 Excel、GeoJSON、PDF、图片导入、真实客户数据、报告导出或二期能力纳入发布主线。
- 更新 `docs/DESIGN_SYSTEM.md`，补充场景驾驶舱首屏判断区和首页 4 个支撑 KPI 的布局规范。
- 更新 `docs/DESIGN_SYSTEM.md`，补充移动端地图筛选浮层与地图工具按钮不得互相遮挡的规范。

### 验证

- 已通过首页视觉验证：使用 Playwright 截图检查 `/overview` 桌面 1440x1000 与移动 390x844 视口，确认健康度判断区、KPI 行和关键指标卡正常渲染，无文字溢出。
- 已通过前端构建：`npm --prefix frontend run build`（构建成功；保留既有 Cesium/Ant Design 大 chunk 提示）。
- 本次首页视觉优化未修改后端代码、依赖、API 契约、数据字段或运行时配置。
- 已通过本地检查：`git status --short --branch`、`git log --oneline -n 8`，确认当前分支和最近提交记录。
- 已通过第一阶段发布检查清单验证：`backend\.venv\Scripts\python.exe -m pytest backend\tests -q --basetemp=backend\.pytest_tmp_codex_release`（19 passed）。
- 已通过第一阶段发布检查清单前端服务测试：`npm --prefix frontend run test:overview`、`npm --prefix frontend run test:page-linkage`、`npm --prefix frontend run test:twin-analysis`、`npm --prefix frontend run test:map`。
- 已通过第一阶段发布检查清单前端构建：`npm --prefix frontend run build`（构建成功；保留既有 Cesium/Ant Design 大 chunk 提示）。
- 已执行六页浏览器回归，覆盖 `/overview`、`/map-twin`、`/plot-detail/demo-ricefield-2025-A04`、`/metric-compare`、`/warnings`、`/system-docs` 的桌面 1440x980 与移动 390x844 视口。
- 已验证上述页面无白屏、无框架错误覆盖层、无关键控制台错误；地图 canvas 与 ECharts 图表均正常渲染；地块画像“定位到地图”、指标对比“查看画像”和预警分析“查看画像”跳转正常。
- 已通过后端测试：`backend\.venv\Scripts\python.exe -m pytest backend\tests -q --basetemp=backend\.pytest_tmp_codex_regression`（19 passed）。首次直接运行受系统临时目录 `C:\Users\Monso\AppData\Local\Temp\pytest-of-Monso` 权限影响失败，改用仓库内临时目录后通过。
- 已通过前端服务测试：`npm --prefix frontend run test:overview`、`npm --prefix frontend run test:page-linkage`、`npm --prefix frontend run test:twin-analysis`、`npm --prefix frontend run test:map`。
- 已通过前端构建：`npm --prefix frontend run build`（构建成功；保留既有 Cesium/Ant Design 大 chunk 提示）。

## 2026-05-26

### 新增

- 新增 `docs/NEXT_ACTION_TODO.md`，将下一步工作拆分为演示脚本、六页回归、地图稳定性、地块画像、指标对比、预警语义、API 类型契约、本地临时目录、部署说明和第一阶段发布检查 10 个可执行待办。
- 每个待办补充目标、建议修改范围、验收命令和可直接复制给 Codex 的提示词，便于后续按任务顺序推进。

### 修改

- 按 `docs/design-reference/system-docs-reference.png` 优化 `系统说明` 页面为项目说明中心，覆盖平台定位、当前数据说明、数字孪生构建流程、当前系统功能、数据来源与生成方式、系统边界、未来演进方向、文档索引和页脚。
- 更新 `README.md` 文档入口，加入下一步待办执行计划。
- 当前数据说明改为优先读取后端标准化 API，展示数据模式、场景 ID、地块数量、指标数量、时间范围和预警数量；页面明确当前为程序生成的模拟数据，不展示真实采集数据或客户来源数据。
- 文档索引由旧表格目录改为文档卡片网格，包含项目计划、系统架构、数据模型、API、设计系统、前端指南、后端指南、用户手册、部署说明、模拟数据指南、指标字典和变更记录；入口仅展示本地仓库路径，不伪装在线文档跳转。
- 更新系统说明页响应式布局，桌面端数字孪生构建流程保持 6 步横向流程卡展示，窄屏纵向堆叠。
- 同步更新系统说明页路由副标题为“了解平台定位、数据来源、功能边界与未来规划。”。

### 文档更新

- 更新 `docs/DESIGN_SYSTEM.md`，补充系统说明页作为说明型页面的布局规范、流程卡片、边界说明卡、未来演进卡和文档索引卡规范。
- 更新 `docs/USER_MANUAL.md`，补充系统说明页展示内容、数据说明、边界说明和文档入口使用方式。
- 更新 `docs/PROJECT_PLAN.md`，将项目定位表述收敛为面向科研展示、项目汇报与教学演示。
- 更新 `README.md`，补充 `docs/NEXT_ACTION_TODO.md` 文档入口。

### 验证

- 本次新增待办文档和 README 入口，不涉及后端代码、前端代码、API 契约或运行时配置，未运行完整前后端测试。
- 已通过后端测试：`backend\.venv\Scripts\python.exe -m pytest backend\tests -q`（首次受系统临时目录权限影响失败，改用仓库内临时目录后 19 passed）。
- 已通过前端服务测试：`npm --prefix frontend run test:overview`、`npm --prefix frontend run test:page-linkage`、`npm --prefix frontend run test:twin-analysis`、`npm --prefix frontend run test:map`。
- 已通过前端构建：`npm --prefix frontend run build`（构建成功；保留既有 Cesium/Ant Design 大 chunk 提示）。
- 已通过 Playwright 截图验证：`/system-docs` 桌面 1440x980 与移动 390x844 视口渲染正常；桌面流程卡保持 6 步横向展示，移动端按单列堆叠。

## 2026-05-22

### 修改

- 修正 `预警分析` 页面左侧环图图例拥挤问题：关闭窄卡片内 ECharts 侧边图例，改为图下方紧凑图例展示类型、数量和占比，避免文字压在圆环上。
- 优化预警地图初始视角，`CesiumMapPanel` 新增 `tightView` 紧凑视角参数，预警页地块在地图中占比更高，编号和风险色块更清晰。
- 按 `docs/design-reference/warnings-analysis-reference.png` 优化 `预警分析` 页面为“风险诊断中心”，形成顶部风险统计卡、紧凑筛选区、预警类型/严重程度分布、预警地块地图、最新预警列表和预警明细表。
- 预警分析页前端基于现有 `/analysis/warnings` 与 `/map/layers` 数据聚合风险总览、受影响地块、受影响指标和地图严重程度着色，未新增后端 API 字段。
- 将 `missing / outlier / error` 等技术字段转换为数据质量预警、农情状态预警、趋势变化预警以及关注/预警/严重等级，补充面向用户的中文预警描述和谨慎建议措施。
- 最新预警列表、地图地块和明细表新增联动：点击预警或地块会选中对应地块、滚动到明细表并高亮对应行；“查看画像”和“定位地图”分别联动地块画像与地图孪生。
- `DataTable` 新增 `rowClassName` 透传能力，并统一表格单元格不换行，支持预警明细表横向滚动和行高亮。
- 按 `docs/design-reference/metric-compare-reference.png` 优化 `指标对比` 页面为多维度指标分析工作台，形成紧凑筛选区、5 个统计卡、地块排行图、区域对比、状态分布、明细数据表和指标说明。
- 指标对比页默认优先展示叶绿素指标；查询/重置按钮遵循统一 `FilterBar` 交互，筛选区显示当前参与对比地块数量。
- 地块排行图按指标值排序，使用正常、关注、预警、严重四级状态色，并新增均值参考线和柱子点击进入地块画像能力。
- 区域对比、状态分布、较均值差值在前端基于现有对比列表聚合；较昨日变化、观测批次和数据来源复用现有地块时序接口补充，未新增后端 API 字段。
- 明细表补齐排名、地块编号、地块名称、区域、当前指标值、较均值差值、较昨日变化、状态、数据来源、观测批次和操作列；“查看画像”和“定位地图”分别联动地块画像与地图孪生。
- `EChartView` 新增通用 click 事件透传，供排行图等图表联动使用。

### 文档更新

- 更新 `docs/DESIGN_SYSTEM.md`，补充预警分析页环图图例不得挤压圆环、预警地图应使用紧凑初始视角的规范。
- 更新 `docs/FRONTEND_GUIDE.md`，补充预警页 `CesiumMapPanel` `tightView` 使用说明。
- 更新 `docs/DESIGN_SYSTEM.md`，新增第 13 章“预警分析页面规范”，补充风险统计卡、筛选区、双环图、预警地图、最新预警、明细表、严重程度颜色、语义映射、建议措施和空状态规范。
- 更新 `docs/FRONTEND_GUIDE.md`，补充预警分析页组件结构、筛选逻辑、前端语义映射、地图/列表/表格联动和路由跳转说明。
- 更新 `docs/USER_MANUAL.md`，补充预警分析页筛选风险、查看分布、点击地图、查看最新预警、进入地块画像和定位地图的操作说明。
- 更新 `docs/DESIGN_SYSTEM.md`，新增第 12 章“指标对比页面规范”，补充筛选、KPI、排行图、区域对比卡、状态分布图、明细表、指标说明和空状态规范。
- 更新 `docs/FRONTEND_GUIDE.md`，补充指标对比页组件结构、前端聚合逻辑、时序补充数据和页面联动说明。
- 更新 `docs/USER_MANUAL.md`，补充指标对比页筛选、排行、区域对比、状态分布、明细表、地块画像和地图定位操作说明。

### 验证

- 已通过后端测试：`backend\.venv\Scripts\python.exe -m pytest backend\tests -q`（19 passed）。
- 已通过前端服务测试：`test:overview`、`test:page-linkage`、`test:twin-analysis`、`test:map`。
- 已通过前端构建：`npm --prefix frontend run build`（构建成功；保留既有 Cesium/Ant Design 大 chunk 提示）。
- 已通过 Playwright 截图验证：`/warnings` 桌面与移动视口渲染正常，风险统计、筛选区、分布图、地图、最新预警和明细表布局可用。
- 已通过 Playwright 截图验证：`/metric-compare` 桌面与移动视口渲染正常，无框架错误页；`/plot-detail/demo-ricefield-2025-B04` 和 `/map-twin?plotId=demo-ricefield-2025-B04` 可正常加载联动目标页。

## 2026-05-21

### 修改

- 按参考图继续优化 `地块画像` 页面：新增动态标题 `地块画像 / {plot_code}`，顶部摘要卡改为横向身份区 + 分隔信息列 + 定位按钮，桌面端保持基础信息 / 指标快照 / 趋势图三栏档案布局。
- 指标快照按指标字典固定展示 11 个核心指标，并对缺失指标显示“暂无数据”；趋势时间范围改为基于当前地块最新观测日期计算，避免近 7/15/30 天在演示历史数据上误判为空。
- 观测批次记录改为基于时序点按观测日期与批次聚合，保留真实批次编号，同时展示最近观测日期、来源、指标数、质量状态和备注。
- 地图页新增读取 `/map-twin?plotId=xxx` 查询参数的初始化联动，画像页“定位到地图”可回到地图并尽量选中当前地块。
- 重构地块画像页（`PlotDetailPage.vue`）为"单地块数字档案"设计：顶部摘要卡（大号编号 + 状态 + 元信息 + 定位到地图）、三栏主体（基础信息 / 指标快照网格 / 单指标趋势图）、底部观测批次表 + 预警与建议面板。
- 指标快照卡新增较上次变化百分比（箭头 + 涨跌色）和左侧 3px 状态色条。
- 趋势图支持指标选择下拉 + 时间范围（近7/15/30天/全部）切换，支持 markArea 显示正常区间。
- 新增预警与建议面板，展示地块相关预警列表及谨慎建议措施。
- 基础信息卡新增面积、品种、播种/插秧/成熟期模拟字段（标注"模拟"），不伪装真实数据。

### 文档更新

- 更新 `docs/DESIGN_SYSTEM.md`，新增第 11 章"地块画像页面规范"（摘要卡、三栏布局、指标快照卡、趋势图、预警建议、模拟字段规则、联动规则）。
- 更新 `docs/FRONTEND_GUIDE.md`，补充地块画像页的三栏布局、指标快照卡结构、趋势图交互和页面联动说明。
- 更新 `docs/USER_MANUAL.md`，补充地块画像页用户操作说明（摘要卡、指标快照、趋势切换、观测批次、预警建议、返回地图联动）。
- 同步修正 `docs/DESIGN_SYSTEM.md` 旧版“地块画像含地图定位栏”表述，明确当前页为摘要卡、三栏主体、底部批次/预警/备注结构。

### 验证

- 已通过后端测试：`backend\.venv\Scripts\python.exe -m pytest backend\tests -q`（19 passed）。
- 已通过前端服务测试：`test:overview`、`test:page-linkage`、`test:twin-analysis`、`test:map`。
- 已通过前端构建：`npm --prefix frontend run build`（构建成功；保留既有 Cesium/Ant Design 大 chunk 提示）。
- 已通过 Playwright 页面检查：`/plot-detail/demo-ricefield-2025-A04` 桌面视口渲染正常，控制台 0 error / 4 warning（均为现有前端依赖提示）。

## 2026-05-20

### 修改

- 优化 `Cesium 地图孪生` 页面为核心空间分析工作台，形成地图主区域、右侧地块详情、下方趋势图、关键指标表和最新观测记录的结构。
- 将地图筛选栏调整为地图顶部浮层，包含指标选择、日期选择、区域选择、查询和重置；查询按钮使用主绿色，重置按钮使用浅色描边。
- 强化 Cesium 地块渲染，新增地块中心编号、选中地块亮色描边和弱发光、缺失数据灰色低透明度、预警地块高亮，以及地图左下角指标色阶图例。
- 优化地图工具，新增定位选中地块、图层透明度、回到默认视角、放大和缩小按钮，统一白底圆角和轻阴影样式。
- 扩展右侧地块详情面板，展示状态、地块编号、区域、名称、面积、演示品种、最近观测、数据来源、观测批次、当前指标、较昨日变化和关键指标快照。
- 新增图层控制开关，支持地块边界、当前指标渲染、预警地块和区域边界显示控制；未新增 GeoJSON 导入、文件上传、地块编辑、测距或绘制功能。

### 文档更新

- 更新 `docs/DESIGN_SYSTEM.md`，补充 Cesium 地图孪生页面视觉规范。
- 更新 `docs/FRONTEND_GUIDE.md`，补充地图页组件分工、筛选、地块点击、趋势和图层交互规则。
- 更新 `docs/USER_MANUAL.md`，同步地图页用户可见操作说明。

### 验证

- 已通过后端测试：`backend\.venv\Scripts\python.exe -m pytest backend\tests -q`。
- 已通过前端服务测试：`npm --prefix frontend run test:overview`、`npm --prefix frontend run test:page-linkage`、`npm --prefix frontend run test:twin-analysis`、`npm --prefix frontend run test:map`。
- 已通过前端构建：`npm --prefix frontend run build`。

## 2026-05-19

### 修改

- 第二阶段优化场景驾驶舱首页，形成程序化稻田场景横幅、5 个核心 KPI、关键指标概览、风险状态分布、区域状态和重点关注地块的驾驶舱结构。
- 首页关键指标概览复用现有 `metrics`、`metric-compare` 和 `plot-series` API，展示作物长势、叶绿素、氮、pH、LAI 的最新值、单位、近 7 次趋势和状态；未新增后端字段。
- 首页交互补齐：重点关注地块跳转地块画像，预警入口跳转预警分析，地图入口跳转 Cesium 地图孪生。
- 前端状态映射补充直接识别 `watch` 和 `warning` 状态值，确保概览页四级状态标签与设计系统一致。
- 前端入口页新增内联 SVG favicon，避免本地浏览器自动请求 `/favicon.ico` 产生 404 控制台错误。
- 重构前端整体视觉风格，统一为浅色科研工作台与绿色稻田数字孪生平台风格。
- 左侧导航改为浅色固定侧栏，当前页面使用绿色高亮；顶部栏改为全局状态、预警入口、文档入口和演示用户信息。
- 优化基础组件样式，统一 `PageContainer`、`FilterBar`、`StatCard`、`ChartCard`、`DataTable`、`StatusTag`、`MetricValueTag` 和 `CesiumMapPanel` 的间距、圆角、阴影、标题和预警色阶。
- 优化场景驾驶舱，新增更强的平台场景横幅与健康度展示，并统一区域预警、质量分布、指标排行和近期预警视觉。
- 优化 Cesium 地图孪生页，提升地图高度和视觉权重，统一地图图例、详情面板、趋势图和筛选摘要。
- 优化地块画像页，新增地块概要区，强化地块编号、区域、最近观测、数据来源、观测批次和完整率展示。
- 优化指标对比页，新增区域对比和状态分布，排行图按质量状态使用统一色阶。
- 优化预警分析页，统一图例与状态分级颜色，强化预警地块分布和地块状态信息。
- 优化系统说明页，聚焦平台定位、当前模拟数据、数字孪生构建流程、系统边界、后续演进和文档索引。
- 收敛第一阶段基础设计系统，统一状态分级命名为 `normal`、`watch`、`warning`、`critical`，并清理前端残留的旧平台提示文案。
- 完整补充 `docs/DESIGN_SYSTEM.md` 长期规范，覆盖平台视觉定位、色彩、布局、组件、图表、地图、文案和后续约束，作为后续页面开发的统一基线。

### 文档更新

- 更新 `docs/DESIGN_SYSTEM.md`，补充第二阶段场景驾驶舱横幅、KPI、关键指标、风险分布、区域状态和重点关注地块规范。
- 更新 `docs/FRONTEND_GUIDE.md`，明确场景驾驶舱首页结构和 API 复用原则。
- 更新 `docs/USER_MANUAL.md`，同步场景驾驶舱第二阶段首页使用说明。
- 更新 `docs/DESIGN_SYSTEM.md`，沉淀参考图提炼出的平台色彩、布局、组件、地图和预警规范。
- 更新 `docs/FRONTEND_GUIDE.md`，补充六页页面结构和视觉实现规则。
- 更新 `docs/USER_MANUAL.md`，同步新版页面功能说明和状态分级说明。

### 验证

- 已通过场景驾驶舱浏览器验证：`http://127.0.0.1:5173/overview` 桌面与移动视口渲染正常，控制台 0 error / 0 warning；重点关注地块、预警入口和地图入口跳转正常。
- 已通过后端测试：`backend\.venv\Scripts\python.exe -m pytest backend\tests -q`。
- 已通过前端服务测试：`npm --prefix frontend run test:overview`、`npm --prefix frontend run test:page-linkage`、`npm --prefix frontend run test:twin-analysis`、`npm --prefix frontend run test:map`。
- 已通过前端构建：`npm --prefix frontend run build`。
- 本地服务检查：已有后端 `http://127.0.0.1:8000/api/health` 返回 200；前端开发服务可通过 `http://127.0.0.1:5174/overview` 访问。

## 2026-05-18

### 新增

- 新增 `docs/CLAUDE_WORKFLOW.md`，明确当前阶段全程优先使用 Claude 开发，统一在 `claude/digital-twin-dev` 分支上工作，并规定任务前后检查清单、验证命令、文档同步规则、Git commit 规则、push 规则与最终回复格式。

### 修改

- `docs/CODEX_WORKFLOW.md` 顶部加入"当前阶段说明"，说明当前阶段 Codex 暂停使用、日常开发改用 Claude；同时去除将"大创答辩 PPT"作为核心开发任务的措辞，明确当前主线是把系统功能和工程结构做扎实，大创答辩保留为后续展示场景。
- `README.md` 文档入口表加入 `docs/CLAUDE_WORKFLOW.md` 与 `docs/CODEX_WORKFLOW.md`，新增"开发协作"段落，指引使用 Claude 工作流和 `claude/digital-twin-dev` 分支。

### 删除

- 删除 `docs/dachuang-pitch/` 下答辩材料（README.md、index.html、立项答辩 PPT），不再作为仓库内长期产出。

### 验证

- 本次为纯文档修改，不涉及后端代码、前端代码、依赖、配置或数据契约，跳过完整前后端测试与构建。

## 2026-05-17

### 新增

- 新增数字孪生场景概览接口 `GET /api/scenarios/{scenario_id}/overview`。
- 新增指标对比接口 `GET /api/analysis/metric-compare`。
- 新增预警分析接口 `GET /api/analysis/warnings`。
- 新增前端“预警分析”页面和 `twinAnalysis` 服务测试。
- 新增大创立项答辩可编辑 PowerPoint：`docs/dachuang-pitch/稻田智研平台立项答辩-张焱哲.pptx`，包含 9 页答辩内容和演讲者备注。

### 修改

- 将项目主线从数据导入/质量报告平台重构为大创答辩用稻田数字孪生可视化平台。
- 前端导航调整为六页闭环：场景驾驶舱、Cesium 地图孪生、地块画像、指标对比、预警分析、系统说明。
- 后端数据模型从 `ImportBatch` / `ImportQualityReport` 语义迁移为 `ObservationBatch` / `DataQualityIssue`。
- 地图、趋势、地块摘要响应不再暴露 Excel 来源文件、工作表或单元格字段。
- `README.md` 和 docs 文档全部更新为新版执行基准。
- 同步更新 `docs/dachuang-pitch/` 与 `docs/superpowers/specs/` 历史材料，避免继续引用旧版导入型 MVP。
- 更新 `docs/dachuang-pitch/README.md`，补充可编辑 PowerPoint 版本说明。

### 删除

- 删除 Excel importer、GeoJSON importer、数据库导入服务和相关测试夹具。
- 删除前端数据导入中心、导入状态组件、导入 API、导入服务和导入测试。
- 删除前端相关性页面和异常识别占位页面，改为预警分析页。
- 移除 `/api/imports`、`/api/imports/{id}/report`、`/api/export/report` 第一阶段接口。
- 后端依赖移除 `pandas` 和 `openpyxl`。

### 验证

- 已通过后端测试：`backend\.venv\Scripts\python.exe -m pytest backend\tests -q`。
- 已通过前端服务测试：`test:overview`、`test:page-linkage`、`test:twin-analysis`、`test:map`。
- 已通过前端构建：`npm --prefix frontend run build`。
- 已通过答辩 PPT 导出与校验：9 页幻灯片、9 组演讲者备注、无空媒体文件，布局检查 0 error / 0 warning。
