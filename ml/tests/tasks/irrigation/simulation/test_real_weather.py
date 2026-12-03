import copy

import numpy as np
import pandas as pd
import pytest

from avonitor_ml.tasks.irrigation.simulation import real_weather
from avonitor_ml.tasks.irrigation.simulation.sites import sample_sites

DAYS = 30
GRID_ELEVATION_M = 1500.0


def fake_record(days: int = 90) -> pd.DataFrame:
    hours = days * 24
    time = pd.date_range("2023-01-01", periods=hours, freq="h")
    hour = time.hour.to_numpy()
    return pd.DataFrame(
        {
            "time": time,
            "temperature_2m": 20 + 5 * np.cos(2 * np.pi * (hour - 14) / 24),
            "dew_point_2m": np.full(hours, 14.0),
            "precipitation": np.where(hour == 15, 2.0, 0.0),
            "shortwave_radiation": np.clip(800 * np.sin(np.pi * (hour - 6) / 12), 0, None),
            "wind_speed_10m": np.full(hours, 2.0),
            "cloud_cover": np.full(hours, 50.0),
            "grid_elevation_m": GRID_ELEVATION_M,
        }
    )


@pytest.fixture
def real_config(small_config):
    config = copy.deepcopy(small_config)
    config["climate_source"] = "open_meteo"
    config["days"] = DAYS
    config["real_climate"]["power_years"] = [2023, 2023]
    config["real_climate"]["augment_frost"] = False
    config["real_climate"]["augment_drought"] = False
    return config


def oni_frame() -> pd.DataFrame:
    return pd.DataFrame({"year": [2023, 2023, 2023], "month": [1, 2, 3], "oni": [-0.7, 0.1, 0.6]})


def records(config: dict, reference_share: float = 0.5) -> real_weather.ClimateRecords:
    """Clima de mentira: ERA5 llueve 2 mm al día y la referencia, una fracción de eso."""
    names = [location["name"] for location in config["real_climate"]["locations"]]
    hourly = {name: fake_record() for name in names}
    months = fake_record().set_index("time")["precipitation"].resample("MS").sum()
    reference = pd.DataFrame(
        {"year": months.index.year, "month": months.index.month,
         "rain_mm": months.to_numpy() * reference_share}
    )  # fmt: skip
    return real_weather.ClimateRecords(
        hourly=hourly, rain_reference={name: reference for name in names}, oni=oni_frame()
    )


def test_enso_phase_uses_the_oni_thresholds():
    times = pd.to_datetime(["2023-01-15", "2023-02-15", "2023-03-15", "2030-01-01"]).to_numpy()
    phase = real_weather.enso_phase(times.reshape(1, -1), oni_frame(), 0.5)
    np.testing.assert_array_equal(phase, [["nina", "neutral", "nino", "neutral"]])


def test_higher_farms_are_colder_by_the_lapse_rate(real_config):
    rng = np.random.default_rng(0)
    sites = sample_sites(4, real_config, rng)
    weather = real_weather.real_weather(sites, records(real_config), real_config, rng)
    mean = weather.air_temperature_c.mean(axis=1)
    expected = 20 - real_config["climate"]["lapse_c_per_m"] * (sites.altitude_m - GRID_ELEVATION_M)
    np.testing.assert_allclose(mean, expected, atol=0.05)


def test_bias_factor_brings_reanalysis_rain_to_the_reference(real_config):
    factors = real_weather.rain_bias_factors(
        records(real_config, 0.25), real_config["real_climate"]
    )
    for monthly in factors.values():
        np.testing.assert_allclose(monthly[:3], 0.25)  # enero a marzo tienen datos
        np.testing.assert_allclose(monthly[3:], 1.0)  # sin datos no se corrige


def test_the_system_sees_raw_open_meteo_rain_and_the_farm_the_corrected_one(real_config):
    rng = np.random.default_rng(1)
    sites = sample_sites(30, real_config, rng)
    weather = real_weather.real_weather(sites, records(real_config, 0.5), real_config, rng)
    assert weather.grid_rain_mm.sum(axis=1) == pytest.approx(np.full(30, 2.0 * DAYS))
    ratio = weather.rain_mm.sum() / weather.grid_rain_mm.sum()
    assert 0.35 < ratio < 0.7  # la finca recibe ~la mitad, con su factor y su ruido


def test_missing_climate_files_explain_how_to_download(real_config, tmp_path):
    with pytest.raises(FileNotFoundError, match="climate_sources"):
        real_weather.load_climate_records(real_config, tmp_path)
