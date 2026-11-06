"""Mock 数据 v2 的集中配置。

所有数值都是演示默认值，规则说明见 docs/IMPORT_GUIDE.md。修改这里的参数时同步更新该文档。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

TZ = timezone(timedelta(hours=8))

SCENARIO_ID = "demo-ricefield-2025"
SCENARIO_NAME = "稻田数字孪生演示场景 2025"
SCENARIO_DESCRIPTION = (
    "寒地单季粳稻模拟场景：吉林松原前郭灌区一带的连片水田上布置两片试验区共 8 个地块，"
    "每块地 1 个田间节点，全场 1 个气象站。全部数据为 Mock 生成，不对应任何真实田块或合作方。"
)
CROP_DESCRIPTION = "寒地单季粳稻（模拟）"
VARIETY_NAME = "寒地粳稻（模拟品种）"
SEASON_START = date(2025, 5, 20)
SEASON_END = date(2025, 9, 30)
DEFAULT_DATE = date(2025, 7, 22)  # 冷害刚过：低温提醒未解除、A02 跌破下限、B02 深水排不掉
GENERATED_AT = datetime(2025, 10, 1, 9, 0, tzinfo=TZ)
RANDOM_SEED = 20250520

# 地块布局：在卫星底图上贴合田埂量取（2026-11-06 核验）。
# 锚点是北排试验一区与南排试验二区之间那条田埂上、第一列地块的西南角。
FIELD_ANCHOR_LON = 124.814346
FIELD_ANCHOR_LAT = 45.011346
FIELD_ROTATION_DEG = 10.5  # 田块行方向相对正东逆时针旋转角
FIELD_COLUMN_WIDTH_M = 47.5
NORTH_ROW_DEPTH_M = 150.0
SOUTH_ROW_DEPTH_M = 100.0
FIELD_INSET_M = 2.5  # 地块边界内缩，避开田埂

# 基准地块 A01 的生育期日历：各阶段起始日。
STAGES: tuple[tuple[str, str, date], ...] = (
    ("recovering", "返青期", date(2025, 5, 20)),
    ("tillering", "分蘖期", date(2025, 6, 1)),
    ("jointing_booting", "拔节孕穗期", date(2025, 7, 5)),
    ("heading_flowering", "抽穗扬花期", date(2025, 8, 1)),
    ("grain_filling", "灌浆结实期", date(2025, 8, 15)),
    ("maturity", "成熟期", date(2025, 9, 15)),
)
STAGE_NAMES = {code: name for code, name, _ in STAGES}
STAGE_NAMES["pre_transplant"] = "插秧前"
STAGE_NAMES["mid_season_drying"] = "晒田"

GDD_BASE_TEMPERATURE = 10.0
DRYING_WINDOW_DAYS = 7  # 分蘖期最后 7 天晒田
FINAL_DRAINAGE_DAYS = 7  # 成熟前 7 天断水落干
COLD_DAY_MEAN_THRESHOLD = 17.0  # 低于此日均温视为冷害风险日
DEEP_WATER_BAND_CM = 5.0  # 深水护胎目标区间宽度（目标水深 − 5 至目标水深）

# 降水过程：(日期, 开始小时, 持续小时, 总降水 mm)
RAIN_EVENTS: tuple[tuple[date, int, int, float], ...] = (
    (date(2025, 5, 28), 3, 5, 8.0),
    (date(2025, 6, 9), 15, 6, 15.0),
    (date(2025, 6, 21), 1, 4, 12.0),
    (date(2025, 6, 27), 18, 5, 25.0),
    (date(2025, 7, 3), 13, 6, 20.0),
    (date(2025, 7, 13), 18, 4, 10.0),
    (date(2025, 7, 19), 9, 8, 18.0),
    (date(2025, 7, 25), 14, 8, 70.0),
    (date(2025, 8, 6), 16, 5, 25.0),
    (date(2025, 8, 18), 2, 6, 14.0),
    (date(2025, 8, 29), 20, 4, 9.0),
    (date(2025, 9, 10), 6, 3, 6.0),
)

# 日均气温锚点（线性插值后叠加噪声）
TEMPERATURE_ANCHORS: tuple[tuple[date, float], ...] = (
    (date(2025, 5, 20), 17.0),
    (date(2025, 6, 15), 21.0),
    (date(2025, 7, 15), 24.0),
    (date(2025, 8, 10), 23.5),
    (date(2025, 8, 31), 21.0),
    (date(2025, 9, 15), 17.5),
    (date(2025, 9, 30), 14.0),
)
# 冷害过程：日均气温覆盖值
COLD_SPELL: dict[date, float] = {
    date(2025, 7, 18): 16.2,
    date(2025, 7, 19): 15.4,
    date(2025, 7, 20): 15.8,
    date(2025, 7, 21): 16.6,
}

# 数据质量事件
A03_OFFLINE = (datetime(2025, 7, 10, 8, 0, tzinfo=TZ), datetime(2025, 7, 12, 15, 0, tzinfo=TZ))
A03_MAINTENANCE_AT = datetime(2025, 7, 12, 16, 0, tzinfo=TZ)
B01_SPIKE_AT = datetime(2025, 8, 20, 3, 0, tzinfo=TZ)
B01_SPIKE_VALUE = 45.0
B04_DRIFT = (datetime(2025, 8, 8, 0, 0, tzinfo=TZ), datetime(2025, 8, 13, 8, 0, tzinfo=TZ))
B04_DRIFT_PER_DAY = 0.8
B04_MAINTENANCE_AT = datetime(2025, 8, 13, 9, 0, tzinfo=TZ)

LAB_DATES = (date(2025, 6, 5), date(2025, 7, 10), date(2025, 8, 20))
SURVEY_INTERVAL_DAYS = 5
FERTILIZATION_DATES = (date(2025, 6, 5), date(2025, 7, 10))
INSPECTION_DATES = (date(2025, 7, 25), date(2025, 8, 10))


@dataclass(frozen=True)
class PlotPersona:
    code: str
    region: str
    row: str  # north / south
    column: int
    label: str
    transplant_date: date = SEASON_START
    development_factor: float = 1.0  # 生育进程系数（模拟品种与管理差异）
    growth_offset: float = 0.0
    percolation_cm_per_day: float = 0.25
    leak_period: tuple[date, date] | None = None  # 田埂渗漏时段
    leak_percolation_cm_per_day: float = 1.0
    leak_irrigation_delay_h: int | None = None  # 渗漏期间管理者没察觉，复水更慢
    irrigation_delay_h: int = 3  # 水位跌破下限后多久开始复水
    drainage_delay_h: int = 6
    drainage_efficiency: float = 1.0
    cold_protection: bool = True
    deep_water_cm: float = 15.0  # 深水护胎目标水深


A02_LEAK = (date(2025, 7, 1), date(2025, 8, 14))
A02_REPAIR_AT = datetime(2025, 8, 14, 16, 0, tzinfo=TZ)

PERSONAS: tuple[PlotPersona, ...] = (
    PlotPersona("A01", "试验一区", "north", 0, "标准管理（对照田）", irrigation_delay_h=2),
    PlotPersona(
        "A02", "试验一区", "north", 1, "7 月起田埂渗漏、复水不及时，未做深水护胎",
        percolation_cm_per_day=0.3, leak_period=A02_LEAK, leak_irrigation_delay_h=18,
        cold_protection=False, growth_offset=-0.01,
    ),
    PlotPersona("A03", "试验一区", "north", 2, "田间节点曾离线", percolation_cm_per_day=0.3, deep_water_cm=14.0),
    PlotPersona(
        "A04", "试验一区", "north", 3, "长势领先",
        development_factor=1.04, growth_offset=0.06, deep_water_cm=12.0,
    ),
    PlotPersona("B01", "试验二区", "south", 0, "水位读数出现毛刺", deep_water_cm=13.0),
    PlotPersona(
        "B02", "试验二区", "south", 1, "排水不畅",
        percolation_cm_per_day=0.2, drainage_delay_h=48, drainage_efficiency=0.12,
    ),
    PlotPersona(
        "B03", "试验二区", "south", 2, "晚插 5 天，长势偏弱",
        transplant_date=date(2025, 5, 25), development_factor=0.96, growth_offset=-0.06, deep_water_cm=10.0,
    ),
    PlotPersona("B04", "试验二区", "south", 3, "水温探头漂移", deep_water_cm=12.0),
)

# 数据来源
SOURCE_BOUNDARY = "source-mock-boundary"
SOURCE_FIELD_NODE = "source-mock-field-node"
SOURCE_WEATHER = "source-mock-weather-station"
SOURCE_SURVEY = "source-mock-survey"
SOURCE_LAB = "source-mock-lab"
SOURCE_FARM_RECORD = "source-mock-farm-record"
SOURCE_DERIVED = "source-derived"

BATCH_PREFIX = {
    SOURCE_FIELD_NODE: "batch-mock-field-node",
    SOURCE_WEATHER: "batch-mock-weather",
    SOURCE_SURVEY: "batch-mock-survey",
    SOURCE_LAB: "batch-mock-lab",
    SOURCE_DERIVED: "batch-derived",
}

FIELD_NODE_METRICS = ("water_level", "water_temperature", "soil_temperature", "soil_moisture")
WEATHER_METRICS = ("air_temperature", "air_humidity", "rainfall")
SURVEY_METRICS = ("plant_height", "leaf_area_index", "chlorophyll")
LAB_METRICS = ("nitrogen", "phosphorus", "potassium", "ph", "organic_matter", "soluble_total_salt")


def plot_id(code: str) -> str:
    return f"{SCENARIO_ID}-{code}"


def field_node_id(code: str) -> str:
    return f"{SCENARIO_ID}-FN-{code}"


WEATHER_STATION_ID = f"{SCENARIO_ID}-WS-01"
WEATHER_STATION_CODE = "WS-01"


def season_days() -> list[date]:
    return [SEASON_START + timedelta(days=offset) for offset in range((SEASON_END - SEASON_START).days + 1)]


def season_hours() -> list[datetime]:
    start = datetime(SEASON_START.year, SEASON_START.month, SEASON_START.day, tzinfo=TZ)
    return [start + timedelta(hours=offset) for offset in range(len(season_days()) * 24)]
