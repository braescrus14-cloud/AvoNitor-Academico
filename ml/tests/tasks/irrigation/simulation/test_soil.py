import numpy as np
import pytest

from avonitor_ml.tasks.irrigation.simulation.soil import (
    MM_PER_M,
    SoilParams,
    depletion_mm,
    is_stressed,
    step,
)

DEEP_WATER_TABLE_M = np.array([20.0])


def loam(**changes: object) -> SoilParams:
    values = {
        "theta_fc": np.array([0.25]),
        "theta_wp": np.array([0.12]),
        "theta_sat": np.array([0.46]),
        "theta_residual": np.array([0.06]),
        "root_depth_m": np.array([0.5]),
        "drainage_per_h": np.array([0.2]),
        "infiltration_mm_h": np.array([12.0]),
        "slope_runoff_fraction": np.array([0.0]),
        "kc": np.array([0.85]),
        "depletion_fraction": 0.5,
        "capillary_max_mm_h": 0.15,
        "capillary_decay_m": 0.6,
        "flood_per_h": 0.2,
    }
    return SoilParams(**{**values, **changes})


def run(theta: float, hours: int, params: SoilParams, **hourly: float) -> np.ndarray:
    state = np.array([theta])
    for _ in range(hours):
        state = step(
            state,
            np.array([hourly.get("rain", 0.0)]),
            np.array([hourly.get("irrigation", 0.0)]),
            np.array([hourly.get("et0", 0.2)]),
            np.array([hourly.get("water_table", DEEP_WATER_TABLE_M[0])]),
            params,
        ).theta
    return state


def test_water_balance_closes_without_groundwater():
    params = loam()
    theta = np.array([0.30])
    result = step(
        theta, np.array([5.0]), np.array([1.0]), np.array([0.3]), DEEP_WATER_TABLE_M, params
    )
    depth_mm = params.root_depth_m * MM_PER_M
    gained = (result.theta - theta) * depth_mm
    expected = 5.0 - result.runoff_mm + 1.0 - result.actual_et_mm - result.drainage_mm
    assert gained == pytest.approx(expected, abs=1e-9)


def test_dry_soil_transpires_less_than_wet_soil():
    params = loam()
    wet = step(np.array([0.25]), 0, 0, np.array([0.3]), DEEP_WATER_TABLE_M, params)
    dry = step(np.array([0.14]), 0, 0, np.array([0.3]), DEEP_WATER_TABLE_M, params)
    assert dry.actual_et_mm[0] < wet.actual_et_mm[0]


def test_rain_beyond_infiltration_capacity_runs_off():
    # 30 mm en una hora superan los 12 mm/h que infiltra el franco.
    downpour = step(np.array([0.2]), np.array([30.0]), 0, 0, DEEP_WATER_TABLE_M, loam())
    assert downpour.runoff_mm[0] == pytest.approx(18.0)


def test_slope_sheds_part_of_a_moderate_rain():
    rain = np.array([10.0])
    flat = step(np.array([0.2]), rain, 0, 0, DEEP_WATER_TABLE_M, loam())
    steep = step(
        np.array([0.2]), rain, 0, 0, DEEP_WATER_TABLE_M, loam(slope_runoff_fraction=np.array([0.3]))
    )
    assert flat.runoff_mm[0] == 0
    assert steep.runoff_mm[0] == pytest.approx(3.0)


def test_shallow_water_table_slows_drying():
    params = loam()
    deep = run(0.2, 240, params, water_table=20.0)
    shallow = run(0.2, 240, params, water_table=0.8)
    assert shallow[0] > deep[0]


def test_water_table_inside_roots_waterlogs_the_soil():
    params = loam()
    flooded = run(0.25, 48, params, water_table=0.2, et0=0.0)
    assert flooded[0] > params.theta_fc[0]


def test_theta_stays_between_residual_and_saturation():
    params = loam()
    assert run(0.07, 2000, params, et0=1.0)[0] >= params.theta_residual[0]
    assert run(0.40, 24, params, rain=500.0, irrigation=100.0)[0] <= params.theta_sat[0]


def test_stress_starts_after_readily_available_water_is_spent():
    params = loam()
    readily_theta = params.theta_fc - params.readily_available_mm / (params.root_depth_m * MM_PER_M)
    assert not is_stressed(readily_theta + 0.001, params)[0]
    assert is_stressed(readily_theta - 0.001, params)[0]
    assert depletion_mm(np.array([0.30]), params)[0] == 0


def test_take_repeats_parameters_per_row():
    params = loam()
    taken = params.take(np.array([0, 0, 0]))
    assert taken.theta_fc.shape == (3,)
    assert taken.depletion_fraction == params.depletion_fraction
