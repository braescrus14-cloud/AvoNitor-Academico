"""La copia de las features en `services/inference` da lo mismo que `serving.latest_features`.

`services/inference` no puede importar `avonitor_ml`, así que tiene su propio cálculo de features
(`irrigation_features.py` e `irrigation_series.py`). Esta prueba lo compara número por número
(igualdad exacta, `NaN` en los mismos lugares) con la referencia de `ml/`, en horas al azar de
una simulación chica con semilla fija: con toda la historia, con menos de 721 h, con horas que
faltan y sin clima. Si falla, se cambió una de las dos copias sin la otra.
"""

import copy
import json
from dataclasses import fields
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from avonitor_inference import irrigation_series
from avonitor_inference.irrigation_model import series_from_hours
from avonitor_inference.schemas import IrrigationPredictRequest
from avonitor_ml.common.config import load_task_config
from avonitor_ml.tasks.irrigation import serving
from avonitor_ml.tasks.irrigation.hourly_features import MIN_HISTORY_H, feature_config
from avonitor_ml.tasks.irrigation.simulation.features import hourly_inputs
from avonitor_ml.tasks.irrigation.simulation.scenario import run_simulation

SEED = 21
SITES = 4
DAYS = 40  # 960 h: alcanza para decidir con 721 h de historia y con menos
DECISIONS_PER_SITE = 5
SHORT_HISTORY_H = 200  # menos de 15 días de lecturas: las features de 30 días quedan NaN
DROPPED_SHARE = 0.08
WEATHER_COLUMNS = ("rain_mm", "et0_mm", "forecast_24h_mm", "precipitation_probability_pct")
INFERENCE_FIXTURE = (
    Path(__file__).resolve().parents[4]
    / "services/inference/tests/data/irrigation_feature_config.json"
)


@pytest.fixture(scope="module")
def inputs():
    config = copy.deepcopy(load_task_config("irrigation_simulation"))
    config |= {"climate_source": "synthetic", "days": DAYS}
    return hourly_inputs(run_simulation(config, seed=SEED, sites_count=SITES))


@pytest.fixture(scope="module")
def irrigation_config() -> dict:
    return load_task_config("irrigation")


def utc_series(inputs, site: int, last_hour: int) -> pd.DataFrame:
    """Serie de una finca hasta `last_hour` con índice UTC, como la guarda la base."""
    columns = {
        field.name: getattr(inputs, field.name)[site, : last_hour + 1]
        for field in fields(inputs)
        if field.name not in ("timestamps", "variety")
    }
    local = pd.DatetimeIndex(inputs.timestamps[site, : last_hour + 1])
    return pd.DataFrame(columns, index=local.tz_localize(serving.LOCAL_TIMEZONE).tz_convert("UTC"))


def without_some_hours(series: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Quita horas al azar (nunca la que se decide): el nodo y el clima no llegaron."""
    dropped = rng.random(len(series)) < DROPPED_SHARE
    dropped[-1] = False
    return series[~dropped]


def without_weather(series: pd.DataFrame) -> pd.DataFrame:
    """Sin ningún dato de clima: el servicio de clima nunca respondió."""
    return series.assign(**dict.fromkeys(WEATHER_COLUMNS, np.nan), weather_missing=True)


def cases(inputs, rng: np.random.Generator):
    """(nombre, serie, variedad) de cada decisión que se compara."""
    hours = inputs.timestamps.shape[1]
    for site in range(SITES):
        variety = str(inputs.variety[site])
        for last_hour in rng.choice(np.arange(24, hours), DECISIONS_PER_SITE, replace=False):
            full = utc_series(inputs, site, int(last_hour))
            yield "completa", full, variety
            yield "corta", full.iloc[-SHORT_HISTORY_H:], variety
            yield "con huecos", without_some_hours(full, rng), variety
            yield "sin clima", without_weather(full), "desconocida"


def as_request(series: pd.DataFrame, variety: str) -> IrrigationPredictRequest:
    """La misma serie como la enviaría el core por HTTP (`null` donde hay NaN)."""
    rows = series.astype(object).where(series.notna(), None)
    hours = [
        {"hour": hour.isoformat(), **row}
        for hour, row in zip(series.index, rows.to_dict("records"), strict=True)
    ]
    return IrrigationPredictRequest(variety=variety, hours=hours)


def assert_identical(expected: dict[str, float], got: dict[str, float], case: str) -> None:
    assert list(got) == list(expected), case
    np.testing.assert_array_equal(
        np.array(list(got.values())), np.array(list(expected.values())), err_msg=case
    )


def test_inference_features_are_identical_to_ml(inputs, irrigation_config):
    block = feature_config(irrigation_config)
    rng = np.random.default_rng(SEED)
    compared = 0
    for case, series, variety in cases(inputs, rng):
        expected = serving.latest_features(series, variety, irrigation_config)
        direct = irrigation_series.latest_features(series, variety, block)
        assert_identical(expected, direct, case)
        request = as_request(series, variety)
        via_http = irrigation_series.latest_features(
            series_from_hours(request.hours), request.variety, block
        )
        assert_identical(expected, via_http, case)
        if case == "corta":
            assert len(series) < MIN_HISTORY_H and np.isnan(expected["soil_moisture_p95_30d_pct"])
        if case == "sin clima":
            assert np.isnan(expected["precipitation_mm"])
        compared += 1
    assert compared == SITES * DECISIONS_PER_SITE * 4


def test_inference_test_fixture_matches_the_training_config(irrigation_config):
    """Las pruebas de la inferencia usan este `feature_config`: debe ser el de `irrigation.yaml`."""
    recorded = json.loads(INFERENCE_FIXTURE.read_text(encoding="utf-8"))
    assert recorded == feature_config(irrigation_config)
