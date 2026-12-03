import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from avonitor_ml.tasks.irrigation.hourly_features import feature_arrays
from avonitor_ml.tasks.irrigation.simulation import features


def test_simulation_produces_every_configured_feature(small_simulation, irrigation_config):
    frame = features.decision_features(
        small_simulation, np.array([0, 1]), np.array([200, 300]), irrigation_config
    )
    features.check_feature_lists(frame, irrigation_config)
    assert frame.shape[0] == 2


def test_missing_readings_stay_missing(small_simulation, irrigation_config):
    arrays = feature_arrays(features.hourly_inputs(small_simulation), irrigation_config)
    offline = small_simulation.faults.node_offline
    if offline.any():
        assert np.isnan(arrays["soil_moisture_pct"][offline]).all()
    assert pd.notna(arrays["hours_since_irrigation"]).all()


FINGERPRINT = Path(__file__).parent / "data" / "feature_fingerprint_seed3.json"


def feature_fingerprint(frame: pd.DataFrame) -> dict[str, dict[str, float]]:
    """Huella de cada feature: datos faltantes, suma y suma ponderada por la posición."""
    weights = (np.arange(len(frame)) % 97 + 1).astype(float)
    return {
        name: {
            "nan": int(column.isna().sum()),
            "sum": float(np.nansum(column.to_numpy())),
            "weighted_sum": float(np.nansum(column.to_numpy() * weights)),
        }
        for name, column in frame.items()
    }


def test_features_keep_the_recorded_fingerprint(small_simulation, irrigation_config):
    """Las features de todas las horas de `small_simulation` no cambian sin querer.

    La huella se grabó con el cálculo original de `simulation/features.py`, antes de separarlo
    en `hourly_features.py`. Si un cambio de las features o del simulador es a propósito, se
    regenera escribiendo `feature_fingerprint(frame)` de esta prueba en `FINGERPRINT`.
    """
    sites, hours = np.indices(small_simulation.observed["soil_moisture_pct"].shape)
    frame = features.decision_features(
        small_simulation, sites.ravel(), hours.ravel(), irrigation_config
    )
    recorded = json.loads(FINGERPRINT.read_text(encoding="utf-8"))
    assert list(frame.columns) == list(recorded)
    for name, values in feature_fingerprint(frame).items():
        assert values["nan"] == recorded[name]["nan"], name
        for key in ("sum", "weighted_sum"):
            assert values[key] == pytest.approx(recorded[name][key], rel=1e-12, abs=1e-9), name
