import math

import numpy as np

from avonitor_ml.tasks.irrigation.simulation import evapotranspiration as et


def test_extraterrestrial_radiation_matches_fao56_example_8():
    # FAO-56, ejemplo 8: 3 de septiembre (día 246) a 20 °S → Ra = 32,2 MJ/m²/día.
    ra = et.extraterrestrial_radiation_mj_m2_day(np.array([246]), -20.0)[0]
    assert math.isclose(ra, 32.2, abs_tol=0.2)


def test_hourly_reference_et_matches_fao56_example_19():
    # FAO-56, ejemplo 19 (N'Diaye, 8 m): 14-15 h, 38 °C, HR 52 %, u2 3,3 m/s,
    # Rs 2,450 MJ/m²/h y Rs/Rso ≈ 0,76 → ET0 = 0,63 mm/h.
    temperature = np.array([38.0])
    vapor = et.saturation_vapor_pressure_kpa(temperature) * 0.52
    et0 = et.reference_et_mm_h(
        temperature, vapor, np.array([2.450]), np.array([0.76]), np.array([3.3]), np.array([8.0])
    )[0]
    assert math.isclose(et0, 0.63, abs_tol=0.03)


def test_reference_et_rises_with_drier_air():
    temperature = np.array([25.0, 25.0])
    saturation = et.saturation_vapor_pressure_kpa(temperature)
    et0 = et.reference_et_mm_h(
        temperature,
        saturation * np.array([0.9, 0.4]),
        np.array([1.5, 1.5]),
        np.array([0.8, 0.8]),
        np.array([1.5, 1.5]),
        np.array([1000.0, 1000.0]),
    )
    assert et0[1] > et0[0]


def test_daylight_profile_sums_one_and_is_dark_at_night():
    profile = et.daylight_profile()
    assert math.isclose(profile.sum(), 1.0)
    assert profile[:6].sum() == 0 and profile[18:].sum() == 0
    assert profile.argmax() in (11, 12)


def test_vapor_pressure_deficit_is_zero_when_saturated():
    deficit = et.vapor_pressure_deficit_kpa(np.array([20.0, 20.0]), np.array([100.0, 50.0]))
    assert deficit[0] == 0
    assert deficit[1] > 1.0
