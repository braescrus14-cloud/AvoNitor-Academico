import copy
from dataclasses import fields

import numpy as np
import pandas as pd
import pytest
from sklearn.tree import DecisionTreeClassifier

from avonitor_ml.common.config import load_task_config
from avonitor_ml.tasks.irrigation import serving, train
from avonitor_ml.tasks.irrigation.hourly_features import MIN_HISTORY_H
from avonitor_ml.tasks.irrigation.labeling import TARGET
from avonitor_ml.tasks.irrigation.simulation.features import decision_features, hourly_inputs
from avonitor_ml.tasks.irrigation.simulation.scenario import Simulation, run_simulation

SITES = 4
DAYS = 45
DECISION_HOUR = DAYS * 24 - 1


@pytest.fixture(scope="module")
def simulation() -> Simulation:
    config = copy.deepcopy(load_task_config("irrigation_simulation"))
    config |= {"climate_source": "synthetic", "days": DAYS}
    return run_simulation(config, seed=11, sites_count=SITES)


@pytest.fixture(scope="module")
def irrigation_config() -> dict:
    return load_task_config("irrigation")


def node_series(simulation: Simulation, site: int, last_hour: int) -> pd.DataFrame:
    """Serie horaria de una finca simulada hasta `last_hour`, como la armaría el core."""
    inputs = hourly_inputs(simulation)
    columns = {
        field.name: getattr(inputs, field.name)[site, : last_hour + 1]
        for field in fields(inputs)
        if field.name not in ("timestamps", "variety")
    }
    index = pd.DatetimeIndex(inputs.timestamps[site, : last_hour + 1])
    return pd.DataFrame(columns, index=index)


def expected_features(simulation, site, hour, irrigation_config) -> pd.Series:
    frame = decision_features(simulation, np.array([site]), np.array([hour]), irrigation_config)
    names = [*irrigation_config["features"], *irrigation_config["temporal_features"]]
    return frame.loc[0, names]


@pytest.mark.parametrize("site", range(SITES))
def test_node_series_gives_the_training_features(simulation, irrigation_config, site):
    hours = [DECISION_HOUR, int(np.argmax(simulation.forecast.outage[site])), 30]
    for hour in hours:
        variety = simulation.sites.variety[site]
        series = node_series(simulation, site, hour)
        got = serving.latest_features(series, variety, irrigation_config)
        expected = expected_features(simulation, site, hour, irrigation_config)
        assert list(got) == list(expected.index)
        np.testing.assert_array_equal(np.array(list(got.values())), expected.to_numpy(float))


def test_thirty_days_of_history_are_enough(simulation, irrigation_config):
    full = node_series(simulation, 0, DECISION_HOUR)
    variety = simulation.sites.variety[0]
    expected = serving.latest_features(full, variety, irrigation_config)
    recent = serving.latest_features(full.iloc[-MIN_HISTORY_H:], variety, irrigation_config)
    # Las horas seguidas de saturación no tienen tope: pueden venir de antes de la ventana.
    names = [name for name in expected if name != "soil_saturation_hours"]
    np.testing.assert_allclose(
        [recent[name] for name in names], [expected[name] for name in names], rtol=1e-9
    )


def test_missing_hours_become_missing_readings(simulation, irrigation_config):
    series = node_series(simulation, 1, DECISION_HOUR)
    variety = simulation.sites.variety[1]
    complete = serving.latest_features(series, variety, irrigation_config)
    without_last_hours = series.drop(series.index[-4:-1])  # tres horas sin telemetría ni clima
    gaps = serving.latest_features(without_last_hours, variety, irrigation_config)
    lost = int(series["soil_moisture_pct"].iloc[-4:-1].notna().sum())
    assert gaps["missing_readings_24h"] == complete["missing_readings_24h"] + lost


def test_missing_weather_and_readings_stay_nan(simulation, irrigation_config):
    series = node_series(simulation, 2, DECISION_HOUR)
    series.iloc[-1, series.columns.get_loc("weather_missing")] = True
    series.iloc[-1, series.columns.get_loc("soil_moisture_pct")] = np.nan
    got = serving.latest_features(
        series, simulation.sites.variety[2], load_task_config("irrigation")
    )
    weather_features = (
        "precipitation_mm",
        "precipitation_probability_pct",
        "precipitation_72h_mm",
        "et0_24h_mm",
        "forecast_precipitation_24h_mm",
    )
    for name in ("soil_moisture_pct", *weather_features):
        assert np.isnan(got[name]), name
    assert not np.isnan(got["hours_since_irrigation"])


def test_utc_index_is_read_as_colombian_local_time(simulation, irrigation_config):
    series = node_series(simulation, 3, DECISION_HOUR)
    variety = simulation.sites.variety[3]
    local = serving.latest_features(series, variety, irrigation_config)
    utc = series.tz_localize(serving.LOCAL_TIMEZONE).tz_convert("UTC")
    assert serving.latest_features(utc, variety, irrigation_config) == pytest.approx(
        local, nan_ok=True
    )


def test_series_must_be_hourly(simulation, irrigation_config):
    series = node_series(simulation, 0, 50)
    series.index = series.index + pd.Timedelta(minutes=10)
    with pytest.raises(ValueError, match="horas en punto"):
        serving.latest_features(series, "hass", irrigation_config)


def test_exported_model_predicts_with_its_threshold(dataset, configs, simulation, tmp_path):
    _, irrigation = configs
    columns = [*irrigation["features"], *irrigation["temporal_features"]]
    estimator = DecisionTreeClassifier(max_depth=4, random_state=0)
    estimator.fit(dataset[columns], dataset[TARGET])
    result = {"_model": estimator, "features": columns, "threshold": 0.3, "params": {},
              "cv_metrics": {}, "test_metrics": {}}  # fmt: skip
    version_dir = train.export_model("decision_tree/temporal", result, irrigation, {}, tmp_path)

    model = serving.load_model(version_dir)
    features = serving.latest_features(
        node_series(simulation, 0, DECISION_HOUR), simulation.sites.variety[0], irrigation
    )
    prediction = serving.predict(model, features)
    assert prediction.model_version == irrigation["training"]["model_version"]
    assert 0 <= prediction.probability <= 1
    assert prediction.irrigation_recommended == (prediction.probability >= 0.3)

    with pytest.raises(ValueError, match="faltan"):
        serving.predict(model, {name: features[name] for name in columns[:-1]})
