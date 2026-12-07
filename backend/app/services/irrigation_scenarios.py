"""情景推演（WP14）：同一季模拟气象下，比较"常规淹灌"与"干湿交替"两种水分管理的用水量与水位过程。

模型与 Mock 数据生成器共用一套简化水量平衡（降水、蒸散、渗漏、灌水、排水，见 app.services.mock.water），
差别只在管理策略。为比较策略本身，推演按"理想执行"处理：水位一到触发线就灌、超过上限就排，
不计 Mock 场景里的人为延迟、田埂渗漏等管理问题；渗漏速率、排水效率、深水护胎水深等田块自身属性沿用各地块设定。

计账在"储水量"空间进行：田面以上 1 cm 水位 = 1 cm 水深；田面以下观测管水位变化 BELOW_SURFACE_FACTOR 倍于水深。
因此灌水、排水、渗漏、蒸散都能按 mm 水深精确累计，并满足：
    灌水 + 降水 = 蒸散 + 渗漏 + 排水 + 储水变化

所有参数为默认值，需与导师或当地农技规范核对；本推演不估算产量。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from functools import lru_cache

from app.schemas.twin_api import (
    IrrigationLevelSeries,
    IrrigationSaving,
    IrrigationScenarioResponse,
    IrrigationStrategy,
    IrrigationTotals,
    PlotIrrigationResult,
    ScenarioDaily,
    ScenarioPhase,
    StrategyLevels,
)
from app.services.mock import build_mock_bundle, config, geometry
from app.services.mock.growth import PlotGrowth
from app.services.mock.water import (
    BELOW_SURFACE_FACTOR,
    DRAIN_MARGIN_CM,
    DRAINAGE_RATE_CM_H,
    IRRIGATION_RATE_CM_H,
    _daily_et,
    cold_protection_days,
)
from app.services.mock.weather import WeatherSeries

FLOODING = "continuous_flooding"
AWD = "awd"
STRATEGY_NAMES = {FLOODING: "常规淹灌", AWD: "干湿交替"}

THRESHOLD_OPTIONS = (10, 15, 20)
DEFAULT_THRESHOLD = 15

INITIAL_LEVEL_CM = 4.0
LEVEL_FLOOR_CM = -25.0  # 观测管最深读数，对应土壤落干极限
LEVEL_CEILING_CM = 25.0  # 田埂高度，超过即溢流（计入排水）
FLOODING_RANGE = (3.0, 8.0)  # 常规淹灌：低于 3 cm 灌到 8 cm
SHALLOW_RANGE = (3.0, 5.0)  # 干湿交替的浅水保护期
AWD_REFILL_CM = 5.0  # 干湿交替复水上限
PRE_HEADING_DAYS = 7  # 抽穗前 7 天进入浅水保护
ROOT_STRESS_LEVEL_CM = -15.0  # 敏感期水位低于此值视为根层缺水风险（安全干湿交替经验阈值）
SENSITIVE_STAGES = {"jointing_booting", "heading_flowering"}
SQUARE_METERS_PER_MU = 10000 / 15


@dataclass(frozen=True)
class Phase:
    code: str
    name: str
    trigger: float | None  # 水位低于此值开始灌水；None 表示不灌
    refill: float  # 灌水灌到此值
    ceiling: float  # 排水排到此值
    margin: float  # 水位超过 ceiling + margin 才排水


PRE_TRANSPLANT = Phase("pre_transplant", "插秧前泡田", SHALLOW_RANGE[0], SHALLOW_RANGE[1], SHALLOW_RANGE[1], DRAIN_MARGIN_CM)
FINAL_DRAINAGE = Phase("final_drainage", "成熟前断水", None, 0.0, 0.0, 0.0)
MID_SEASON_DRYING = Phase("mid_season_drying", "分蘖末晒田", None, 0.0, 0.0, 0.0)


def _flooding() -> Phase:
    low, high = FLOODING_RANGE
    return Phase("flooding", "淹灌", low, high, high, DRAIN_MARGIN_CM)


def _shallow(name: str) -> Phase:
    low, high = SHALLOW_RANGE
    return Phase("shallow", name, low, high, high, DRAIN_MARGIN_CM)


def _awd(threshold: int) -> Phase:
    # 排水上限与常规淹灌相同（8 cm）：差别只在何时灌、灌到多少，雨水和护胎后的余水任其自然消落。
    return Phase("awd", f"干湿交替（落干至 −{threshold} cm）", -float(threshold), AWD_REFILL_CM, FLOODING_RANGE[1], DRAIN_MARGIN_CM)


def _deep_water(growth: PlotGrowth) -> Phase:
    high = growth.persona.deep_water_cm
    return Phase("deep_water", "深水护胎", high - config.DEEP_WATER_BAND_CM, high, high, DRAIN_MARGIN_CM)


def strategy_rules(threshold: int) -> dict[str, list[str]]:
    low, high = FLOODING_RANGE
    s_low, s_high = SHALLOW_RANGE
    return {
        FLOODING: [
            f"插秧后全程保持 {low:g} – {high:g} cm 水层：低于 {low:g} cm 灌到 {high:g} cm，不晒田。",
            "拔节孕穗期遇低温（日均气温 < 17 ℃）灌深水护胎。",
            f"成熟前 {config.FINAL_DRAINAGE_DAYS} 天断水落干。",
        ],
        AWD: [
            f"返青期、抽穗前 {PRE_HEADING_DAYS} 天至扬花结束保持浅水 {s_low:g} – {s_high:g} cm。",
            f"其余时段自然落干，水位降到田面下 {threshold} cm 再灌到 {AWD_REFILL_CM:g} cm；雨后积水不超过 {FLOODING_RANGE[1]:g} cm 不排。",
            f"分蘖末晒田 {config.DRYING_WINDOW_DAYS} 天；拔节孕穗期遇低温灌深水护胎。",
            f"成熟前 {config.FINAL_DRAINAGE_DAYS} 天断水落干。",
        ],
    }


def phase_on(strategy: str, growth: PlotGrowth, day: date, cold_days: set[date], threshold: int) -> Phase:
    final_start = growth.final_drainage_start()
    if final_start is not None and day >= final_start:
        return FINAL_DRAINAGE
    if day < growth.persona.transplant_date:
        return PRE_TRANSPLANT
    stage = growth.stage_on(day)
    if stage == "jointing_booting" and day in cold_days:
        return _deep_water(growth)
    if strategy == FLOODING:
        return _flooding()
    window = growth.drying_window()
    if window is not None and window[0] <= day <= window[1]:
        return MID_SEASON_DRYING
    if stage == "recovering":
        return _shallow("返青浅水")
    heading = growth.stage_starts.get("heading_flowering")
    filling = growth.stage_starts.get("grain_filling")
    if heading is not None and heading - timedelta(days=PRE_HEADING_DAYS) <= day and (filling is None or day < filling):
        return _shallow("抽穗扬花浅水")
    return _awd(threshold)


def _storage(level: float) -> float:
    """观测管水位 → 储水量（相对田面的水深，cm）。"""
    return level if level >= 0 else level / BELOW_SURFACE_FACTOR


def _level(storage: float) -> float:
    return storage if storage >= 0 else storage * BELOW_SURFACE_FACTOR


@dataclass
class PlotRun:
    strategy: str
    levels: list[float] = field(default_factory=list)
    irrigation_cm: float = 0.0
    irrigation_count: int = 0
    drainage_cm: float = 0.0
    percolation_cm: float = 0.0
    et_cm: float = 0.0
    rainfall_cm: float = 0.0
    storage_change_cm: float = 0.0
    no_standing_water_hours: int = 0
    root_stress_hours: int = 0
    daily_irrigation_cm: dict[date, float] = field(default_factory=dict)


def simulate_strategy(strategy: str, growth: PlotGrowth, weather: WeatherSeries, threshold: int) -> PlotRun:
    persona = growth.persona
    cold_days = cold_protection_days(weather)
    floor = _storage(LEVEL_FLOOR_CM)
    storage = _storage(INITIAL_LEVEL_CM)
    start_storage = storage
    run = PlotRun(strategy=strategy)
    irrigating = False
    draining = False

    for index, moment in enumerate(weather.hours):
        day = moment.date()
        phase = phase_on(strategy, growth, day, cold_days, threshold)

        # 自然过程：降水、蒸散、渗漏（田面无水时渗漏减弱，与 Mock 生成器一致）
        rain = weather.rainfall[index] / 10
        weight = 0.85 / 12 if 6 <= moment.hour < 18 else 0.15 / 12
        et = _daily_et(weather, day) * weight
        percolation = persona.percolation_cm_per_day / 24 * (0.3 if storage < 0 else 1.0)
        storage += rain
        loss = et + percolation
        if storage - loss < floor:  # 落干到极限后损失按比例缩减
            scale = max(0.0, storage - floor) / loss if loss > 0 else 0.0
            et, percolation = et * scale, percolation * scale
            loss = et + percolation
        storage -= loss
        run.rainfall_cm += rain
        run.et_cm += et
        run.percolation_cm += percolation

        # 灌水：理想执行，一到触发线当小时开灌
        if phase.trigger is None:
            irrigating = False
        elif not irrigating and _level(storage) < phase.trigger:
            irrigating = True
            run.irrigation_count += 1
        if irrigating:
            need = _storage(phase.refill) - storage
            applied = max(0.0, min(IRRIGATION_RATE_CM_H, need))
            storage += applied
            run.irrigation_cm += applied
            run.daily_irrigation_cm[day] = run.daily_irrigation_cm.get(day, 0.0) + applied
            if applied >= need:
                irrigating = False

        # 排水：超过上限 + 余量开始排，排到上限
        if not irrigating:
            if not draining and _level(storage) > phase.ceiling + phase.margin:
                draining = True
            if draining:
                drained = min(DRAINAGE_RATE_CM_H * persona.drainage_efficiency, storage - _storage(phase.ceiling))
                drained = max(0.0, drained)
                storage -= drained
                run.drainage_cm += drained
                if _level(storage) <= phase.ceiling + 1e-9:
                    draining = False
        else:
            draining = False

        # 田埂溢流
        if storage > LEVEL_CEILING_CM:
            run.drainage_cm += storage - LEVEL_CEILING_CM
            storage = LEVEL_CEILING_CM

        level = _level(storage)
        run.levels.append(round(level, 2))
        if level < 0:
            run.no_standing_water_hours += 1
        if growth.stage_on(day) in SENSITIVE_STAGES and level < ROOT_STRESS_LEVEL_CM:
            run.root_stress_hours += 1

    run.storage_change_cm = storage - start_storage
    return run


@dataclass
class PlotScenario:
    persona: config.PlotPersona
    area_mu: float
    runs: dict[str, PlotRun]
    phases: dict[str, list[tuple[str, str, date, date]]]


def _phase_segments(strategy: str, growth: PlotGrowth, weather: WeatherSeries, threshold: int) -> list[tuple[str, str, date, date]]:
    cold_days = cold_protection_days(weather)
    segments: list[tuple[str, str, date, date]] = []
    for day in config.season_days():
        phase = phase_on(strategy, growth, day, cold_days, threshold)
        if segments and segments[-1][1] == phase.name:
            code, name, start, _ = segments[-1]
            segments[-1] = (code, name, start, day)
        else:
            segments.append((phase.code, phase.name, day, day))
    return segments


@lru_cache(maxsize=len(THRESHOLD_OPTIONS))
def run_scenarios(threshold: int = DEFAULT_THRESHOLD) -> dict[str, PlotScenario]:
    bundle = build_mock_bundle()
    result: dict[str, PlotScenario] = {}
    for persona in config.PERSONAS:
        growth = bundle.growth[persona.code]
        result[persona.code] = PlotScenario(
            persona=persona,
            area_mu=geometry.plot_area_mu(persona),
            runs={code: simulate_strategy(code, growth, bundle.weather, threshold) for code in (FLOODING, AWD)},
            phases={code: _phase_segments(code, growth, bundle.weather, threshold) for code in (FLOODING, AWD)},
        )
    return result


def area_m2(area_mu: float) -> float:
    return area_mu * SQUARE_METERS_PER_MU


# ---- 接口响应组装 ----


def _round(value: float, digits: int = 1) -> float:
    return round(value + 0.0, digits)


def _totals(strategy: str, run: PlotRun, area: float) -> IrrigationTotals:
    return IrrigationTotals(
        strategy_code=strategy,
        irrigation_mm=_round(run.irrigation_cm * 10),
        irrigation_m3=_round(run.irrigation_cm / 100 * area),
        irrigation_count=run.irrigation_count,
        rainfall_mm=_round(run.rainfall_cm * 10),
        drainage_mm=_round(run.drainage_cm * 10),
        percolation_mm=_round(run.percolation_cm * 10),
        evapotranspiration_mm=_round(run.et_cm * 10),
        storage_change_mm=_round(run.storage_change_cm * 10),
        no_standing_water_hours=run.no_standing_water_hours,
        root_stress_hours=run.root_stress_hours,
    )


def _saving(flooding: IrrigationTotals, awd: IrrigationTotals) -> IrrigationSaving:
    return IrrigationSaving(
        irrigation_m3=_round(flooding.irrigation_m3 - awd.irrigation_m3),
        irrigation_mm=_round(flooding.irrigation_mm - awd.irrigation_mm),
        irrigation_percent=(
            _round((flooding.irrigation_m3 - awd.irrigation_m3) / flooding.irrigation_m3 * 100)
            if flooding.irrigation_m3 > 0 else None
        ),
        irrigation_count=flooding.irrigation_count - awd.irrigation_count,
    )


def _field_totals(strategy: str, scenarios: dict[str, PlotScenario]) -> IrrigationTotals:
    """全场合计：体积直接相加，水深按面积加权，小时数为各地块之和。"""
    total_area = sum(area_m2(item.area_mu) for item in scenarios.values())

    def weighted(attr: str) -> float:
        return sum(getattr(item.runs[strategy], attr) * area_m2(item.area_mu) for item in scenarios.values()) / total_area * 10

    return IrrigationTotals(
        strategy_code=strategy,
        irrigation_mm=_round(weighted("irrigation_cm")),
        irrigation_m3=_round(sum(item.runs[strategy].irrigation_cm / 100 * area_m2(item.area_mu) for item in scenarios.values())),
        irrigation_count=sum(item.runs[strategy].irrigation_count for item in scenarios.values()),
        rainfall_mm=_round(weighted("rainfall_cm")),
        drainage_mm=_round(weighted("drainage_cm")),
        percolation_mm=_round(weighted("percolation_cm")),
        evapotranspiration_mm=_round(weighted("et_cm")),
        storage_change_mm=_round(weighted("storage_change_cm")),
        no_standing_water_hours=sum(item.runs[strategy].no_standing_water_hours for item in scenarios.values()),
        root_stress_hours=sum(item.runs[strategy].root_stress_hours for item in scenarios.values()),
    )


def assumptions(threshold: int) -> list[str]:
    return [
        "两种策略使用同一季模拟气象（降水、气温）和各地块相同的渗漏速率、排水效率与生育期进程，差别只在水分管理。",
        "按理想执行推演：水位一到触发线即开始灌水（每小时 20 mm），超过上限即排水；不计人为延迟、田埂渗漏等管理问题。",
        f"根层缺水风险：拔节孕穗期、抽穗扬花期水位低于田面下 {abs(ROOT_STRESS_LEVEL_CM):g} cm 的小时数（安全干湿交替经验阈值）。",
        "水量平衡：灌水 + 降水 = 蒸散 + 渗漏 + 排水 + 储水变化；全场水深按地块面积加权。",
        f"当前干湿交替落干深度为田面下 {threshold} cm；全部参数为默认值，需与导师或当地农技规范核对。",
        "本推演不估算产量与品质，节水效果需结合田间试验验证。",
    ]


def build_response(scenario_id: str, plot_code: str, threshold: int) -> IrrigationScenarioResponse:
    scenarios = run_scenarios(threshold)
    rules = strategy_rules(threshold)
    field_totals = [_field_totals(code, scenarios) for code in (FLOODING, AWD)]

    plots = []
    for code, item in scenarios.items():
        area = area_m2(item.area_mu)
        results = [_totals(strategy, item.runs[strategy], area) for strategy in (FLOODING, AWD)]
        plots.append(PlotIrrigationResult(
            plot_id=config.plot_id(code),
            plot_code=code,
            region=item.persona.region,
            area_mu=item.area_mu,
            results=results,
            saving=_saving(results[0], results[1]),
        ))

    selected = scenarios[plot_code]
    weather = build_mock_bundle().weather
    daily_rain: dict[date, float] = {}
    for moment, rain in zip(weather.hours, weather.rainfall):
        daily_rain[moment.date()] = daily_rain.get(moment.date(), 0.0) + rain
    cumulative = {code: 0.0 for code in (FLOODING, AWD)}
    daily = []
    for day in config.season_days():
        for strategy in (FLOODING, AWD):
            cumulative[strategy] += sum(
                item.runs[strategy].daily_irrigation_cm.get(day, 0.0) / 100 * area_m2(item.area_mu)
                for item in scenarios.values()
            )
        daily.append(ScenarioDaily(
            date=day,
            rainfall_mm=_round(daily_rain.get(day, 0.0)),
            cumulative_irrigation_m3={strategy: _round(value) for strategy, value in cumulative.items()},
        ))

    return IrrigationScenarioResponse(
        scenario_id=scenario_id,
        awd_threshold_cm=threshold,
        threshold_options=list(THRESHOLD_OPTIONS),
        root_stress_level_cm=ROOT_STRESS_LEVEL_CM,
        season_start=config.SEASON_START,
        season_end=config.SEASON_END,
        strategies=[IrrigationStrategy(code=code, name=STRATEGY_NAMES[code], rules=rules[code]) for code in (FLOODING, AWD)],
        field=field_totals,
        saving=_saving(field_totals[0], field_totals[1]),
        plots=plots,
        series=IrrigationLevelSeries(
            plot_id=config.plot_id(plot_code),
            plot_code=plot_code,
            start=weather.hours[0],
            step_hours=1,
            levels=[StrategyLevels(strategy_code=code, values=selected.runs[code].levels) for code in (FLOODING, AWD)],
        ),
        phases=[
            ScenarioPhase(strategy_code=strategy, code=code, name=name, start_date=start, end_date=end)
            for strategy in (FLOODING, AWD)
            for code, name, start, end in selected.phases[strategy]
        ],
        daily=daily,
        assumptions=assumptions(threshold),
    )
