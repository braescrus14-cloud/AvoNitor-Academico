import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
import sklearn
from fastapi.testclient import TestClient
from sklearn.tree import DecisionTreeClassifier

from avonitor_inference.main import create_app

# El `feature_config` de `ml/configs/irrigation.yaml`; una prueba de `ml/` lo mantiene al día.
FEATURE_CONFIG = Path(__file__).parent / "data" / "irrigation_feature_config.json"
TEST_VERSION = "irrigation-prueba"
TEST_THRESHOLD = 0.4
LAST_HOUR = datetime(2026, 11, 19, 13, tzinfo=UTC)


@pytest.fixture(scope="session")
def feature_config() -> dict:
    return json.loads(FEATURE_CONFIG.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def feature_names(feature_config) -> list[str]:
    return [*feature_config["features"], *feature_config["temporal_features"]]


def export_model(folder: Path, estimator, metadata: dict) -> Path:
    """Escribe un modelo con el formato de `ml/` (`train.export_model`)."""
    folder.mkdir(parents=True, exist_ok=True)
    joblib.dump(estimator, folder / "model.joblib")
    (folder / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return folder


@pytest.fixture(scope="session")
def model_dir(tmp_path_factory, feature_config, feature_names) -> Path:
    """Árbol chico entrenado aquí sobre datos al azar: riega si el suelo está seco."""
    rng = np.random.default_rng(0)
    rows = pd.DataFrame(rng.uniform(0, 100, (400, len(feature_names))), columns=feature_names)
    rows.loc[rng.random(400) < 0.1, "soil_moisture_p95_30d_pct"] = np.nan
    estimator = DecisionTreeClassifier(max_depth=3, random_state=0)
    estimator.fit(rows, rows["soil_moisture_pct"] < 40)
    metadata = {
        "model_version": TEST_VERSION,
        "scikit_learn": sklearn.__version__,
        "features": feature_names,
        "feature_config": feature_config,
        "threshold": TEST_THRESHOLD,
    }
    return export_model(tmp_path_factory.mktemp("models") / TEST_VERSION, estimator, metadata)


@pytest.fixture(scope="session")
def client(model_dir) -> TestClient:
    return TestClient(create_app(model_dir))


def hour_row(hour: datetime, **values) -> dict:
    """Una hora completa de la serie del nodo, con valores plausibles."""
    return {
        "hour": hour.isoformat().replace("+00:00", "Z"),
        "soil_moisture_pct": 41.2,
        "air_temperature_c": 22.0,
        "air_humidity_pct": 70.0,
        "light_detected": 1.0 if 11 <= hour.hour <= 23 else 0.0,
        "rain_mm": 0.0,
        "et0_mm": 0.12,
        "forecast_24h_mm": 3.1,
        "precipitation_probability_pct": 40.0,
        "weather_missing": False,
        "irrigated": False,
        **values,
    }


def hourly_payload(count: int, variety: str | None = "hass", last: datetime = LAST_HOUR) -> dict:
    """Petición con `count` horas seguidas que terminan en `last`; el suelo se va secando."""
    hours = [last - timedelta(hours=count - 1 - index) for index in range(count)]
    rows = [
        hour_row(hour, soil_moisture_pct=round(60 - 25 * index / max(count - 1, 1), 1))
        for index, hour in enumerate(hours)
    ]
    return {"variety": variety, "hours": rows}


@pytest.fixture(scope="session")
def make_payload():
    """`hourly_payload` como fixture: con `--import-mode=importlib` no se importa `conftest`."""
    return hourly_payload


@pytest.fixture(scope="session")
def make_hour():
    """`hour_row` como fixture."""
    return hour_row
