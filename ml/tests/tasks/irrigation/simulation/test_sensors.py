from dataclasses import replace

import numpy as np

from avonitor_ml.tasks.irrigation.simulation.sensors import (
    SoilProbe,
    observe_air,
    sample_faults,
    sample_sensor_profiles,
)
from avonitor_ml.tasks.irrigation.simulation.sites import sample_sites

HOURS = 48
YEAR_H = 8766


def setup(config: dict, seed: int = 0, hours: int = HOURS):
    rng = np.random.default_rng(seed)
    sites = sample_sites(4, config, rng)
    profiles = sample_sensor_profiles(sites, config, rng)
    faults = sample_faults(sites.count, hours, config, rng)
    clean = replace(
        faults,
        soil_stuck=np.zeros((sites.count, hours), dtype=bool),
        soil_disconnected=np.zeros((sites.count, hours), dtype=bool),
        dht_dropout=np.zeros((sites.count, hours), dtype=bool),
        node_offline=np.zeros((sites.count, hours), dtype=bool),
    )
    return sites, profiles, clean


def test_disconnected_probe_reads_zero_like_dry_soil(small_config):
    sites, profiles, faults = setup(small_config)
    faults.soil_disconnected[:, 1] = True
    probe = SoilProbe(sites, profiles, faults)
    wet = sites.theta_fc
    assert (probe.read(wet, 0) > 0).all()
    assert (probe.read(wet, 1) == 0).all()


def test_stuck_probe_repeats_its_last_reading(small_config):
    sites, profiles, faults = setup(small_config)
    faults.soil_stuck[:, 1:] = True
    probe = SoilProbe(sites, profiles, faults)
    first = probe.read(sites.theta_fc, 0)
    later = probe.read(sites.theta_wp, 1)
    np.testing.assert_array_equal(first, later)


def test_wetter_soil_reads_higher(small_config):
    sites, profiles, faults = setup(small_config)
    probe = SoilProbe(sites, profiles, faults)
    dry = probe.read(sites.theta_wp, 0)
    wet = probe.read(sites.theta_sat, 1)
    assert (wet > dry).all()


def test_corrosion_drift_lowers_the_reading_over_time(small_config):
    small_config["sensors"]["soil"]["drift_pct_per_year"] = [10.0, 10.0]
    small_config["sensors"]["soil"]["noise_sd_pct"] = 0.0
    sites, profiles, faults = setup(small_config, hours=YEAR_H)
    faults = replace(faults, salinity_pct=np.zeros_like(faults.salinity_pct))
    probe = SoilProbe(sites, profiles, faults)
    theta = (sites.theta_fc + sites.theta_wp) / 2
    drop = probe.read(theta, 0) - probe.read(theta, YEAR_H - 1)
    np.testing.assert_allclose(drop, 10.0, atol=0.2)  # 10 puntos en un año


def test_dht11_reports_whole_numbers_inside_its_range(small_config, small_simulation):
    small_config["sensors"]["dht_weights"] = {"dht11": 1.0}
    weather = small_simulation.weather
    sites = small_simulation.sites
    rng = np.random.default_rng(1)
    profiles = sample_sensor_profiles(sites, small_config, rng)
    hours = weather.rain_mm.shape[1]
    faults = sample_faults(sites.count, hours, small_config, rng)
    air = observe_air(weather, profiles, faults, small_config, rng)
    humidity = air["air_humidity_pct"][~np.isnan(air["air_humidity_pct"])]
    np.testing.assert_array_equal(humidity, np.round(humidity))
    assert humidity.min() >= 20 and humidity.max() <= 90


def test_offline_node_sends_nothing(small_config, small_simulation):
    rng = np.random.default_rng(2)
    sites, weather = small_simulation.sites, small_simulation.weather
    profiles = sample_sensor_profiles(sites, small_config, rng)
    faults = sample_faults(sites.count, weather.rain_mm.shape[1], small_config, rng)
    faults.node_offline[:, :10] = True
    air = observe_air(weather, profiles, faults, small_config, rng)
    for values in air.values():
        assert np.isnan(values[:, :10]).all()
