import copy

import numpy as np
import pytest

from avonitor_ml.tasks.irrigation.review_adaptation import shifted_simulation
from avonitor_ml.tasks.irrigation.review_cold_start import installed
from avonitor_ml.tasks.irrigation.review_metrics import (
    calibration_error,
    decision_index,
    sequence_window,
)
from avonitor_ml.tasks.irrigation.review_models import build_estimator
from avonitor_ml.tasks.irrigation.simulated_dataset import build_dataset
from avonitor_ml.tasks.irrigation.simulation.features import hourly_inputs


@pytest.fixture(scope="module")
def simulated(configs):
    simulation, irrigation = configs
    return build_dataset(simulation, irrigation, seed=5, rows=500, sites=4)


def test_sequence_window_only_looks_back(simulated):
    dataset, simulation = simulated
    window = sequence_window(dataset, simulation, hours=12, step_h=3)
    sites, hours = decision_index(dataset, simulation)
    # La lectura de la hora de decisión es la feature `soil_moisture_pct` del dataset.
    np.testing.assert_array_equal(
        window["seq_soil_moisture_pct_0h"].to_numpy(), dataset["soil_moisture_pct"].to_numpy()
    )
    # La lluvia del bloque 0 son las tres horas anteriores a `h`, sin la de `h`.
    rain = np.nan_to_num(simulation.weather.grid_rain_mm)
    expected = rain[sites, hours - 1] + rain[sites, hours - 2] + rain[sites, hours - 3]
    np.testing.assert_allclose(window["seq_rain_mm_0h"].to_numpy(), expected)


def test_calibration_error_tells_calibrated_from_overconfident():
    rng = np.random.default_rng(0)
    score = rng.uniform(size=20000)
    calibrated = (rng.uniform(size=score.size) < score).astype(int)
    assert calibration_error(calibrated, score, bins=10) < 0.02
    assert calibration_error(np.zeros(score.size, dtype=int), score, bins=10) > 0.4


def test_installed_node_has_no_readings_or_irrigation_before_install(simulated):
    _, simulation = simulated
    inputs = hourly_inputs(simulation)
    install = np.full(inputs.soil_moisture_pct.shape[0], 500)
    fresh = installed(inputs, install)
    assert np.isnan(fresh.soil_moisture_pct[:, :500]).all()
    assert not fresh.irrigated[:, :500].any()
    np.testing.assert_array_equal(
        fresh.soil_moisture_pct[:, 500:], inputs.soil_moisture_pct[:, 500:]
    )
    # El clima sigue: el core lo trae de Open-Meteo aunque el nodo sea nuevo.
    np.testing.assert_array_equal(fresh.rain_mm, inputs.rain_mm)


def test_shifted_simulation_changes_a_copy(configs):
    simulation, _ = configs
    original = copy.deepcopy(simulation)
    shifted = shifted_simulation(simulation, {"depletion_fraction": 0.3, "soil": {"gain": [1, 1]}})
    assert shifted["label"]["depletion_fraction"] == 0.3
    assert shifted["sensors"]["soil"]["gain"] == [1, 1]
    assert simulation == original


def test_unknown_candidate_kind_is_rejected():
    with pytest.raises(ValueError, match="desconocido"):
        build_estimator({"kind": "xgboost", "params": {}}, seed=0)
