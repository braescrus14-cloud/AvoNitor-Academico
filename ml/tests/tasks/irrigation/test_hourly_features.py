import numpy as np

from avonitor_ml.tasks.irrigation import hourly_features as features
from avonitor_ml.tasks.irrigation.simulation.forecast import window_sum


def test_window_sum_counts_the_current_hour_both_ways():
    values = np.array([[1.0, 2.0, 3.0, 4.0]])
    np.testing.assert_array_equal(window_sum(values, 2, future=False), [[1, 3, 5, 7]])
    np.testing.assert_array_equal(window_sum(values, 2, future=True), [[3, 5, 7, 4]])


def test_previous_hours_exclude_what_has_not_happened_yet():
    rain = np.array([[0.0, 5.0, 0.0, 1.0]])
    np.testing.assert_array_equal(features._previous_hours(rain, 2), [[0, 0, 5, 5]])


def test_hours_since_irrigation_counts_only_past_events():
    irrigated = np.array([[False, True, False, False, True]])
    since = features._hours_since(irrigated, cap=10)
    np.testing.assert_array_equal(since, [[10, 10, 1, 2, 3]])


def test_saturation_hours_reset_when_the_soil_drains():
    wet = np.array([[True, True, False, True]])
    np.testing.assert_array_equal(features._consecutive(wet), [[1, 2, 0, 1]])


def test_calibration_normalizes_two_probes_with_different_offsets():
    hours = features.CALIBRATION_WINDOW_H
    cycle = 40 + 20 * np.sin(np.linspace(0, 20 * np.pi, hours))
    probes = np.vstack([cycle, cycle + 25.0])  # la misma humedad, sondas descalibradas
    relative = features._calibration(probes)["soil_moisture_relative_30d"][:, -1]
    assert abs(relative[0] - relative[1]) < 0.01
