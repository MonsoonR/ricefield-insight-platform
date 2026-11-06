from app.core.metric_dictionary import DEFAULT_METRIC_CODE, METRIC_DICTIONARY, get_metric_by_code, get_metric_codes
from app.schemas.data_model import DailyMetricValue, MetricObservation, TwinScenario


CORE_METRIC_CODES = {
    "water_level",
    "water_temperature",
    "soil_temperature",
    "air_temperature",
    "air_humidity",
    "rainfall",
    "crop_growth",
}
AUXILIARY_METRIC_CODES = {"soil_moisture", "plant_height", "leaf_area_index", "chlorophyll"}
DERIVED_METRIC_CODES = {"accumulated_temperature"}
SECONDARY_METRIC_CODES = {
    "nitrogen",
    "phosphorus",
    "potassium",
    "ph",
    "organic_matter",
    "soluble_total_salt",
}

REQUIRED_METRIC_FIELDS = {
    "metric_code",
    "metric_name",
    "category",
    "unit",
    "value_type",
    "precision",
    "normal_range",
    "color_scale",
    "description",
    "source_type",
    "level",
    "priority",
    "frequency",
    "aggregation",
}

REQUIRED_OBSERVATION_FIELDS = {
    "id",
    "plot_id",
    "plot_code",
    "device_id",
    "metric_code",
    "value",
    "unit",
    "observed_at",
    "batch_id",
    "data_source_id",
    "quality_flag",
}

REQUIRED_SCENARIO_FIELDS = {
    "scenario_id",
    "scenario_name",
    "description",
    "data_mode",
    "plot_count",
    "metric_count",
    "date_range",
    "created_at",
    "default_date",
    "crop",
}


def test_metric_dictionary_matches_v2_water_and_growth_baseline():
    assert set(get_metric_codes()) == (
        CORE_METRIC_CODES | AUXILIARY_METRIC_CODES | DERIVED_METRIC_CODES | SECONDARY_METRIC_CODES
    )
    assert get_metric_by_code("maturity_prediction") is None
    assert DEFAULT_METRIC_CODE == "water_level"


def test_metric_priorities_follow_dictionary_tiers():
    for metric in METRIC_DICTIONARY:
        if metric.metric_code in CORE_METRIC_CODES:
            assert metric.priority == "core"
        elif metric.metric_code in AUXILIARY_METRIC_CODES:
            assert metric.priority == "auxiliary"
        elif metric.metric_code in DERIVED_METRIC_CODES:
            assert metric.priority == "derived"
        else:
            assert metric.priority == "secondary"


def test_each_metric_has_required_dictionary_fields():
    for metric in METRIC_DICTIONARY:
        metric_data = metric.model_dump()
        assert REQUIRED_METRIC_FIELDS <= metric_data.keys()
        assert metric.normal_range.min <= metric.normal_range.max


def test_weather_metrics_are_scenario_level_and_rainfall_is_summed():
    for code in ("air_temperature", "air_humidity", "rainfall"):
        assert get_metric_by_code(code).level == "scenario"
    assert get_metric_by_code("rainfall").aggregation == "sum"


def test_water_level_has_stage_targets_for_every_stage():
    water_level = get_metric_by_code("water_level")
    assert water_level.stage_ranges is not None
    assert {
        "recovering",
        "tillering",
        "mid_season_drying",
        "jointing_booting",
        "heading_flowering",
        "grain_filling",
        "maturity",
    } <= water_level.stage_ranges.keys()
    assert water_level.stage_ranges["grain_filling"].min == -15


def test_observation_schemas_keep_long_table_traceability_fields():
    assert REQUIRED_OBSERVATION_FIELDS <= MetricObservation.model_fields.keys()
    assert REQUIRED_OBSERVATION_FIELDS <= DailyMetricValue.model_fields.keys()


def test_twin_scenario_schema_matches_v2_entry_contract():
    assert REQUIRED_SCENARIO_FIELDS <= TwinScenario.model_fields.keys()
