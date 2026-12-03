from dataclasses import replace

import numpy as np
import pytest

from avonitor_ml.tasks.irrigation.labeling import TARGET
from avonitor_ml.tasks.irrigation.simulation.labels import cold_limits, decision_labels

HORIZON_H = 24


def decisions(simulation, rows: int = 400, seed: int = 0):
    rng = np.random.default_rng(seed)
    n_sites, n_hours = simulation.theta_start.shape
    return rng.integers(0, n_sites, rows), rng.integers(0, n_hours - HORIZON_H, rows)


def test_stressed_soil_needs_water_unless_it_is_freezing(small_simulation, irrigation_config):
    sites, hours = decisions(small_simulation)
    labels = decision_labels(
        small_simulation,
        sites,
        hours,
        HORIZON_H,
        cold_limits(small_simulation.sites.variety, irrigation_config),
    )
    stressed_now = labels["hours_to_stress"] == 0
    assert (labels.loc[stressed_now & ~labels["frost_block"], TARGET] == 1).all()
    assert (labels.loc[labels["frost_block"], TARGET] == 0).all()


def test_freezing_blocks_irrigation(small_simulation, irrigation_config):
    sites, hours = decisions(small_simulation)
    frozen = replace(
        small_simulation,
        weather=replace(
            small_simulation.weather,
            air_temperature_c=np.full_like(small_simulation.weather.air_temperature_c, -1.0),
        ),
    )
    labels = decision_labels(
        frozen,
        sites,
        hours,
        HORIZON_H,
        cold_limits(small_simulation.sites.variety, irrigation_config),
    )
    assert labels[TARGET].sum() == 0


def test_a_downpour_ahead_removes_the_need_to_irrigate(small_simulation, irrigation_config):
    sites, hours = decisions(small_simulation)
    dry_run = decision_labels(
        small_simulation,
        sites,
        hours,
        HORIZON_H,
        cold_limits(small_simulation.sites.variety, irrigation_config),
    )
    rainy = replace(
        small_simulation,
        weather=replace(
            small_simulation.weather,
            rain_mm=np.full_like(small_simulation.weather.rain_mm, 10.0),
        ),
    )
    wet_run = decision_labels(
        rainy,
        sites,
        hours,
        HORIZON_H,
        cold_limits(small_simulation.sites.variety, irrigation_config),
    )
    assert wet_run[TARGET].sum() < dry_run[TARGET].sum()


def test_decisions_need_a_full_horizon(small_simulation, irrigation_config):
    last_hour = small_simulation.theta_start.shape[1] - 1
    with pytest.raises(ValueError, match="horizonte"):
        decision_labels(
            small_simulation, np.array([0]), np.array([last_hour]), HORIZON_H,
            cold_limits(small_simulation.sites.variety, irrigation_config),
        )  # fmt: skip
