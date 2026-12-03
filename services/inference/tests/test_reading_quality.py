import numpy as np
import pytest

from avonitor_inference.reading_quality import (
    AIR_MISSING_HOURS,
    DISCONNECTED_HOURS,
    LIGHT_WINDOW_H,
    SATURATED_HOURS,
    STUCK_HOURS,
    NodeSeries,
    check_series,
)

HOURS = 96
# A las 05:00 UTC son las 00:00 en Colombia: la fila 0 es medianoche local.
START_UTC_HOUR = 5


def healthy(hours: int = HOURS, seed: int = 3) -> dict[str, np.ndarray]:
    """Un nodo sano: suelo que se seca despacio con ruido, aire con dato, luz de día."""
    rng = np.random.default_rng(seed)
    utc_hour = (START_UTC_HOUR + np.arange(hours)) % 24
    local = (utc_hour - 5) % 24
    return {
        "soil_pct": np.round(55 - 0.1 * np.arange(hours) + rng.normal(0, 0.4, hours), 1),
        "temperature_c": 20 + rng.normal(0, 1, hours),
        "humidity_pct": 70 + rng.normal(0, 3, hours),
        "light": ((local >= 7) & (local <= 17)).astype(float),
        "rain_mm": np.zeros(hours),
        "irrigated": np.zeros(hours, dtype=bool),
        "utc_hour": utc_hour,
    }


def last(name: str, **columns) -> bool:
    """Si la revisión `name` se cumple en la última hora de la serie."""
    return bool(check_series(NodeSeries(**columns))[name][-1])


def test_a_healthy_node_has_no_findings():
    masks = check_series(NodeSeries(**healthy()))
    assert {name: bool(mask.any()) for name, mask in masks.items()} == dict.fromkeys(masks, False)


def test_a_reading_frozen_for_hours_is_a_stuck_probe():
    columns = healthy()
    columns["soil_pct"][-STUCK_HOURS:] = 41.3
    assert last("soil_stuck", **columns)
    columns["soil_pct"][-STUCK_HOURS] = 41.2  # una hora menos congelada no alcanza
    assert not last("soil_stuck", **columns)


def test_a_sudden_drop_to_zero_is_a_loose_probe_but_drying_slowly_is_not():
    columns = healthy()
    columns["soil_pct"][-DISCONNECTED_HOURS:] = 0.0
    assert last("soil_disconnected", **columns)
    # Un suelo muy seco que baja a 0 % poco a poco no es una sonda suelta.
    columns["soil_pct"][-6:] = [3.1, 2.0, 1.2, 0.4, 0.0, 0.0]
    assert not last("soil_disconnected", **columns)


def test_a_whole_day_at_100_is_saturated_but_a_few_rainy_hours_are_not():
    columns = healthy()
    columns["soil_pct"][-SATURATED_HOURS:] = 100.0
    assert last("soil_saturated", **columns)
    columns["soil_pct"][: -SATURATED_HOURS + 1] = 50.0
    columns["soil_pct"][-SATURATED_HOURS + 1 :] = 100.0
    assert not last("soil_saturated", **columns)


def test_an_unexplained_jump_is_flagged_but_rain_or_irrigation_explain_a_rise():
    columns = healthy()
    columns["soil_pct"][-1] = columns["soil_pct"][-2] + 30
    assert last("soil_jump", **columns)
    rainy = {**columns, "rain_mm": np.where(np.arange(HOURS) == HOURS - 1, 8.0, 0.0)}
    assert not last("soil_jump", **rainy)
    watered = {**columns, "irrigated": np.arange(HOURS) == HOURS - 2}
    assert not last("soil_jump", **watered)
    columns["soil_pct"][-1] = columns["soil_pct"][-2] - 30  # caer 30 puntos en una hora tampoco
    assert last("soil_jump", **columns)


@pytest.mark.parametrize(("value", "name"), [(0.0, "light_never"), (1.0, "light_at_night")])
def test_a_light_sensor_that_never_changes_is_flagged(value, name):
    columns = healthy()
    columns["light"][-LIGHT_WINDOW_H:] = value
    assert last(name, **columns)


def test_a_cloudy_morning_with_some_light_is_not_a_blind_ldr():
    columns = healthy()
    local = (columns["utc_hour"] - 5) % 24
    window = np.arange(HOURS) >= HOURS - LIGHT_WINDOW_H
    # Dos días nublados: solo el mediodía del segundo deja pasar algo de luz.
    columns["light"][window] = 0.0
    columns["light"][(local == 12) & (np.arange(HOURS) >= HOURS - 24)] = 0.3
    assert not last("light_never", **columns)


def test_soil_without_air_readings_for_hours_is_a_silent_air_sensor():
    columns = healthy()
    columns["temperature_c"][-AIR_MISSING_HOURS:] = np.nan
    columns["humidity_pct"][-AIR_MISSING_HOURS:] = np.nan
    assert last("air_sensor_missing", **columns)
    # Si tampoco llegó el suelo es el nodo sin conexión, que ya avisa la regla fija.
    columns["soil_pct"][-AIR_MISSING_HOURS:] = np.nan
    assert not last("air_sensor_missing", **columns)


def test_reconnecting_the_probe_inside_an_hour_is_not_a_jump():
    """El caso del 25-11 en `nodo-esp32-001`: la sonda suelta (0 %) se conectó a las 17:45 en
    suelo regado. La hora mezcla 6 lecturas en 0 % y 15 en 100 % y promedia 71,4 %; la
    siguiente promedia 100 %. Comparar los promedios daba un salto que no existió."""
    columns = healthy()
    columns["soil_pct"][-6:] = [0.0, 0.0, 0.0, np.nan, 71.4, 100.0]
    columns["soil_min_pct"] = columns["soil_pct"].copy()
    columns["soil_max_pct"] = columns["soil_pct"].copy()
    columns["soil_min_pct"][-2], columns["soil_max_pct"][-2] = 0.0, 100.0
    assert not last("soil_jump", **columns)
    # Sin el mínimo y el máximo (un core viejo) se sigue comparando con el promedio.
    del columns["soil_min_pct"], columns["soil_max_pct"]
    assert last("soil_jump", **columns)


def test_losing_the_probe_inside_an_hour_is_not_a_jump():
    """Al revés: la sonda se suelta a mitad de hora; la caída del promedio es la sonda suelta,
    no un salto del suelo."""
    columns = healthy()
    columns["soil_min_pct"] = columns["soil_pct"].copy()
    columns["soil_max_pct"] = columns["soil_pct"].copy()
    columns["soil_pct"][-1] = columns["soil_pct"][-2] - 30
    columns["soil_min_pct"][-1] = 0.0
    assert not last("soil_jump", **columns)


def test_a_node_that_starts_at_zero_has_a_loose_probe():
    """El 25-11 `nodo-esp32-001` arrancó con la sonda suelta (ADC 4095, 0 %): no había lectura
    anterior de la que caer, y no se avisaba."""
    columns = healthy()
    columns["soil_pct"][:] = np.nan
    columns["soil_pct"][-DISCONNECTED_HOURS:] = 0.0
    assert last("soil_disconnected", **columns)
    # Un suelo en 0 % toda la ventana pudo secarse antes de ella: no frena el riego.
    columns = healthy()
    columns["soil_pct"][:] = 0.0
    assert not last("soil_disconnected", **columns)
    # Un suelo que se secó hasta 0 % con lecturas antes sigue sin ser una sonda suelta.
    columns = healthy()
    columns["soil_pct"][-6:] = [3.1, 2.0, 1.2, 0.4, 0.0, 0.0]
    assert not last("soil_disconnected", **columns)
