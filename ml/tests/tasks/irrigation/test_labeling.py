import math

import pandas as pd
import pytest

from avonitor_ml.common.config import load_task_config
from avonitor_ml.tasks.irrigation.labeling import (
    RULE_COLUMN,
    TARGET,
    LabelingThresholds,
    label_irrigation,
)

CONFIG = load_task_config("irrigation")
HASS = LabelingThresholds.from_config(CONFIG, "hass", "dht22")

# Lectura que termina en R6 (regar): suelo seco, sin lluvia y sin frío.
DRY_ROW = {
    "soil_moisture_pct": 30.0,
    "air_temperature_c": 20.0,
    "air_humidity_pct": 70.0,
    "light_detected": 1,
    "precipitation_mm": 0.0,
    "precipitation_probability_pct": 10.0,
}


def label_one(thresholds: LabelingThresholds = HASS, **changes: float) -> tuple[int, str]:
    labeled = label_irrigation(pd.DataFrame([{**DRY_ROW, **changes}]), thresholds)
    return int(labeled[TARGET].iloc[0]), str(labeled[RULE_COLUMN].iloc[0])


def test_dry_soil_without_blocks_recommends_irrigation():
    assert label_one() == (1, "R6")


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"soil_moisture_pct": 90.0}, (0, "R1")),
        ({"soil_moisture_pct": 89.9}, (0, "R5")),
        ({"precipitation_mm": 15.0}, (0, "R2")),
        ({"precipitation_mm": 14.9}, (1, "R6")),
        ({"precipitation_probability_pct": 70.0}, (0, "R3")),
        ({"precipitation_probability_pct": 69.9}, (1, "R6")),
        ({"air_temperature_c": 2.5}, (0, "R4")),
        ({"air_temperature_c": 2.6}, (1, "R6")),
        ({"soil_moisture_pct": 45.0}, (1, "R6")),
        ({"soil_moisture_pct": 45.1}, (0, "R5")),
    ],
)
def test_each_threshold_is_inclusive_on_the_blocking_side(changes, expected):
    assert label_one(**changes) == expected


def test_first_matching_rule_wins():
    assert label_one(soil_moisture_pct=95.0, precipitation_mm=30.0) == (0, "R1")
    assert label_one(precipitation_mm=20.0, precipitation_probability_pct=90.0) == (0, "R2")


def test_heat_does_not_block_irrigation():
    assert label_one(air_temperature_c=34.0) == (1, "R6")


def test_humidity_and_light_do_not_change_the_label():
    assert label_one(air_humidity_pct=20.0, light_detected=0) == (1, "R6")


@pytest.mark.parametrize(
    ("variety", "sensor", "guard_c"),
    [("hass", "dht11", 4.0), ("lorena", "dht22", 4.5), ("criollo", "dht11", 6.0)],
)
def test_cold_guard_is_variety_threshold_plus_sensor_error(variety, sensor, guard_c):
    thresholds = LabelingThresholds.from_config(CONFIG, variety, sensor)
    assert math.isclose(thresholds.cold_guard_c, guard_c)
    assert label_one(thresholds, air_temperature_c=guard_c) == (0, "R4")


def test_most_conservative_takes_the_highest_cold_guard():
    thresholds = LabelingThresholds.most_conservative(CONFIG, "dht22")
    assert math.isclose(thresholds.cold_guard_c, 4.5)
    assert label_one(thresholds, air_temperature_c=4.5) == (0, "R4")


def test_variety_name_ignores_case_and_spaces():
    assert LabelingThresholds.from_config(CONFIG, " Hass ", "dht22") == HASS


@pytest.mark.parametrize(("variety", "sensor"), [("fuerte", "dht22"), ("hass", "bme280")])
def test_unknown_variety_or_sensor_is_rejected(variety, sensor):
    with pytest.raises(ValueError, match="Use un[ao] de"):
        LabelingThresholds.from_config(CONFIG, variety, sensor)


def test_missing_column_is_rejected():
    frame = pd.DataFrame([DRY_ROW]).drop(columns="precipitation_mm")
    with pytest.raises(ValueError, match="precipitation_mm"):
        label_irrigation(frame, HASS)


def test_incomplete_rows_are_not_labeled():
    frame = pd.DataFrame([DRY_ROW, {**DRY_ROW, "soil_moisture_pct": None}])
    with pytest.raises(ValueError, match="1 filas"):
        label_irrigation(frame, HASS)


def test_input_frame_is_not_modified():
    frame = pd.DataFrame([DRY_ROW])
    label_irrigation(frame, HASS)
    assert TARGET not in frame.columns
