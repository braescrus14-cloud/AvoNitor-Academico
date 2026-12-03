import copy

import numpy as np
import pandas as pd

from avonitor_ml.tasks.irrigation.simulation.sites import sample_sites
from avonitor_ml.tasks.irrigation.simulation.weather import simulate_weather

YEARS = 2


def two_years_of_weather(config: dict, sites: int = 30):
    config = copy.deepcopy(config)
    config["days"] = 365 * YEARS
    rng = np.random.default_rng(11)
    farms = sample_sites(sites, config, rng)
    return farms, simulate_weather(farms, config, rng)


def test_annual_rain_and_evapotranspiration_are_plausible_for_santander(small_config):
    _, weather = two_years_of_weather(small_config)
    rain_per_year = weather.rain_mm.sum(axis=1) / YEARS
    et0_per_day = weather.et0_mm_h.sum(axis=1) / (365 * YEARS)
    assert 700 < rain_per_year.mean() < 2500
    assert 2.5 < et0_per_day.mean() < 5.0  # umbrales.md 1.1: ETc del orden de 3-4 mm/día


def test_rain_follows_the_bimodal_andean_regime(small_config):
    _, weather = two_years_of_weather(small_config)
    monthly = pd.Series(weather.rain_mm.sum(axis=0), index=weather.timestamps[0])
    by_month = monthly.groupby(monthly.index.month).sum()
    wet_months = by_month[[4, 5, 10, 11]].mean()
    dry_months = by_month[[1, 2, 7, 8]].mean()
    assert wet_months > 1.5 * dry_months


def test_highland_hass_farms_are_colder_than_lowland_criollo(small_config):
    farms, weather = two_years_of_weather(small_config)
    mean_temperature = weather.air_temperature_c.mean(axis=1)
    hass = mean_temperature[farms.variety == "hass"].mean()
    criollo = mean_temperature[farms.variety == "criollo"].mean()
    assert hass < criollo - 5


def test_humidity_stays_within_physical_limits(small_config):
    _, weather = two_years_of_weather(small_config, sites=5)
    assert weather.air_humidity_pct.min() >= 0
    assert weather.air_humidity_pct.max() <= 100
    assert (weather.shortwave_mj_m2_h >= 0).all()


def test_same_seed_gives_the_same_weather(small_config):
    _, first = two_years_of_weather(small_config, sites=3)
    _, second = two_years_of_weather(small_config, sites=3)
    np.testing.assert_array_equal(first.rain_mm, second.rain_mm)
