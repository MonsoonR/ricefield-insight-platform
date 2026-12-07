"""v2 新增接口路由：只做参数校验与错误转换，业务逻辑在 app.services.twin_endpoints。"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from app.api.mvp import _ensure_metric_exists, _ensure_scenario_exists, get_mvp_data_store
from app.schemas.twin_api import (
    DateQuery,
    DeviceDetailResponse,
    DevicesResponse,
    FarmEventsQuery,
    FarmEventsResponse,
    GrowthStagesResponse,
    IrrigationScenarioQuery,
    IrrigationScenarioResponse,
    RangeQuery,
    ReminderDetailResponse,
    ReminderRulesResponse,
    RemindersQuery,
    RemindersResponse,
    TimelineQuery,
    TimelineResponse,
    TrendCompareQuery,
    TrendCompareResponse,
    WeatherSeriesResponse,
)
from app.services import irrigation_scenarios, twin_endpoints
from app.services.mvp_data import MvpDataStore

router = APIRouter(tags=["孪生 v2 接口"])

Store = Annotated[Any, Depends(get_mvp_data_store)]


def _mock_store(data_store: Any, scenario_id: str | None) -> MvpDataStore:
    _ensure_scenario_exists(scenario_id, data_store)
    if not isinstance(data_store, MvpDataStore):
        raise HTTPException(status_code=501, detail="当前数据后端暂不支持该接口（阶段 B 接入）")
    return data_store


def _ensure_plot(store: MvpDataStore, plot_id: str | None) -> None:
    if plot_id and store.get_plot(plot_id) is None:
        raise HTTPException(status_code=404, detail=f"未找到地块：{plot_id}")


@router.get("/devices", response_model=DevicesResponse)
def read_devices(query: Annotated[DateQuery, Depends()], data_store: Store) -> DevicesResponse:
    _mock_store(data_store, query.scenario_id)
    return twin_endpoints.list_devices(query.date)


@router.get("/devices/{device_id}", response_model=DeviceDetailResponse)
def read_device(device_id: str, query: Annotated[DateQuery, Depends()], data_store: Store) -> DeviceDetailResponse:
    _mock_store(data_store, query.scenario_id)
    detail = twin_endpoints.get_device(device_id, query.date)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"未找到设备：{device_id}")
    return detail


@router.get("/weather/series", response_model=WeatherSeriesResponse)
def read_weather_series(query: Annotated[RangeQuery, Depends()], data_store: Store) -> WeatherSeriesResponse:
    store = _mock_store(data_store, query.scenario_id)
    return twin_endpoints.weather_series(store, query)


@router.get("/plots/{plotId}/growth-stages", response_model=GrowthStagesResponse)
def read_growth_stages(plotId: str, query: Annotated[DateQuery, Depends()], data_store: Store) -> GrowthStagesResponse:
    store = _mock_store(data_store, query.scenario_id)
    result = twin_endpoints.growth_stages(store, plotId)
    if result is None:
        raise HTTPException(status_code=404, detail=f"未找到地块：{plotId}")
    return result


@router.get("/scenarios/{scenario_id}/timeline", response_model=TimelineResponse)
def read_timeline(scenario_id: str, query: Annotated[TimelineQuery, Depends()], data_store: Store) -> TimelineResponse:
    store = _mock_store(data_store, scenario_id)
    _ensure_plot(store, query.plot_id)
    return twin_endpoints.timeline(query)


@router.get("/farm-events", response_model=FarmEventsResponse)
def read_farm_events(query: Annotated[FarmEventsQuery, Depends()], data_store: Store) -> FarmEventsResponse:
    store = _mock_store(data_store, query.scenario_id)
    _ensure_plot(store, query.plot_id)
    return twin_endpoints.farm_events(query)


@router.get("/reminders/rules", response_model=ReminderRulesResponse)
def read_reminder_rules(query: Annotated[DateQuery, Depends()], data_store: Store) -> ReminderRulesResponse:
    _mock_store(data_store, query.scenario_id)
    return twin_endpoints.reminder_rules()


@router.get("/reminders", response_model=RemindersResponse)
def read_reminders(query: Annotated[RemindersQuery, Depends()], data_store: Store) -> RemindersResponse:
    store = _mock_store(data_store, query.scenario_id)
    _ensure_plot(store, query.plot_id)
    return twin_endpoints.list_reminders(query)


@router.get("/reminders/{reminder_id}", response_model=ReminderDetailResponse)
def read_reminder(reminder_id: str, query: Annotated[DateQuery, Depends()], data_store: Store) -> ReminderDetailResponse:
    _mock_store(data_store, query.scenario_id)
    detail = twin_endpoints.reminder_detail(reminder_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"未找到提醒：{reminder_id}")
    return detail


@router.get("/analysis/trend-compare", response_model=TrendCompareResponse)
def read_trend_compare(query: Annotated[TrendCompareQuery, Depends()], data_store: Store) -> TrendCompareResponse:
    store = _mock_store(data_store, query.scenario_id)
    _ensure_metric_exists(query.metric_code)
    return twin_endpoints.trend_compare(store, query)


@router.get("/analysis/irrigation-scenarios", response_model=IrrigationScenarioResponse)
def read_irrigation_scenarios(query: Annotated[IrrigationScenarioQuery, Depends()], data_store: Store) -> IrrigationScenarioResponse:
    """情景推演：同一气象下常规淹灌与干湿交替的模拟用水量与水位过程对比。"""
    store = _mock_store(data_store, query.scenario_id)
    if query.awd_threshold_cm not in irrigation_scenarios.THRESHOLD_OPTIONS:
        options = ' / '.join(str(item) for item in irrigation_scenarios.THRESHOLD_OPTIONS)
        raise HTTPException(status_code=422, detail=f"落干深度只支持 {options} cm")
    plot_code = "A01"
    if query.plot_id:
        plot = store.get_plot(query.plot_id)
        if plot is None:
            raise HTTPException(status_code=404, detail=f"未找到地块：{query.plot_id}")
        plot_code = plot.plot_code
    scenario_id = query.scenario_id or store.get_current_scenario().scenario_id
    return irrigation_scenarios.build_response(scenario_id, plot_code, query.awd_threshold_cm)
