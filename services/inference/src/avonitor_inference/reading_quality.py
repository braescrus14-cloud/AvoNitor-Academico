"""Calidad de la lectura (ADR 0013, tarea 1): el detector `quality`.

Es una base estadística por nodo, no un modelo entrenado: no hay datos reales etiquetados de
fallas (ADR 0013). Cada revisión mira la serie horaria del nodo, la misma que recibe el modelo
de riego (`IrrigationHour`), y dice qué está mal en la última hora. Los umbrales se eligieron
midiendo aciertos y falsas alarmas en la simulación de `ml/` con fallas inyectadas
(`ml/src/avonitor_ml/tasks/reading_quality/`, resultados en `docs/ml/calidad-lectura.md`): son
[PROVISIONAL] hasta compararlos con el piloto.

Las funciones trabajan sobre la serie completa y devuelven, por revisión, una máscara con las
horas en que se cumple. El servicio solo mira la última hora; `ml/` evalúa todas.
"""

from dataclasses import dataclass

import numpy as np

MODEL_VERSION = "quality-0.1.1"

# Sonda pegada: el mismo valor exacto (ni 0 ni 100 %) en tantas horas seguidas. Con el ruido
# del YL-100 dos promedios horarios iguales casi no pasan si la sonda lee.
STUCK_HOURS = 6
# Sonda suelta: el ADC en 4095 da 0 % exacto (`docs/hardware`). Horas seguidas en 0 %, a las
# que se llegó de golpe desde al menos `DISCONNECTED_FROM_PCT`: un suelo muy seco baja a 0 % poco
# a poco y no es una sonda suelta (en la simulación, sin esta condición daba hasta 105 falsas
# alarmas al año en 40 nodos). Si el tramo en 0 % es lo primero que llegó, también cuenta.
DISCONNECTED_HOURS = 2
DISCONNECTED_FROM_PCT = 5.0
# Lectura saturada: 100 % exacto todo un día. Una lluvia fuerte satura unas horas; un día
# entero apunta a la calibración húmeda o a la sonda en agua (los datos del laboratorio del
# 21-11 dieron 100 % en el 58 % de las lecturas).
SATURATED_HOURS = 24
# Salto imposible: puntos de humedad en una hora sin riego ni lluvia en esa hora o la anterior.
JUMP_PCT = 20.0
# Lluvia (mm en la hora) que explica una subida del suelo.
RAIN_EXPLAINS_MM = 1.0
# Luz: horas de día (10 a 14 h de Colombia) y de noche (0 a 4 h) que se miran en dos días.
DAY_HOURS = (10, 11, 12, 13, 14)
NIGHT_HOURS = (0, 1, 2, 3, 4)
LIGHT_WINDOW_H = 48
# Mínimo de horas de día o de noche con dato en la ventana para opinar sobre la LDR.
LIGHT_MIN_HOURS = 6
# Sensor del aire sin responder: horas seguidas con suelo pero sin temperatura ni humedad.
AIR_MISSING_HOURS = 3
COLOMBIA_UTC_OFFSET_H = -5

CHECKS = (
    "soil_stuck",
    "soil_disconnected",
    "soil_saturated",
    "soil_jump",
    "light_never",
    "light_at_night",
    "air_sensor_missing",
)


@dataclass(frozen=True)
class NodeSeries:
    """La serie horaria de un nodo, en orden y sin huecos (`NaN` = no llegó).

    `utc_hour` es la hora del día en UTC (0-23) de cada fila; `irrigated` dice si se regó en
    `[h, h + 1)`, y la lectura de `h` resume `(h − 1, h]`, como en el core. `soil_min_pct` y
    `soil_max_pct` son la lectura más baja y la más alta de la hora; sin ellas (un core que no
    las manda) se usa el promedio.
    """

    soil_pct: np.ndarray
    temperature_c: np.ndarray
    humidity_pct: np.ndarray
    light: np.ndarray
    rain_mm: np.ndarray
    irrigated: np.ndarray
    utc_hour: np.ndarray
    soil_min_pct: np.ndarray | None = None
    soil_max_pct: np.ndarray | None = None


def _run_length(condition: np.ndarray) -> np.ndarray:
    """Cuántas horas seguidas, terminando en cada hora, se cumple `condition`."""
    runs = np.zeros(condition.shape, dtype=int)
    count = 0
    for index, value in enumerate(condition):
        count = count + 1 if value else 0
        runs[index] = count
    return runs


def _previous(values: np.ndarray, fill: float = np.nan) -> np.ndarray:
    """El valor de la hora anterior (`fill` en la primera)."""
    return np.concatenate(([fill], values[:-1]))


def _forward_filled(values: np.ndarray) -> np.ndarray:
    """Cada hora sin dato toma el último valor que sí llegó (`NaN` antes del primero)."""
    present = ~np.isnan(values)
    last_seen = np.maximum.accumulate(np.where(present, np.arange(values.size), -1))
    return np.where(last_seen >= 0, values[np.maximum(last_seen, 0)], np.nan)


def _before_run(condition: np.ndarray, values: np.ndarray) -> np.ndarray:
    """En cada hora en que se cumple `condition`, el valor justo antes de que empezara ese
    tramo seguido (`NaN` si el tramo empieza en la primera hora); `NaN` en las demás horas."""
    out = np.full(values.shape, np.nan)
    entry = np.nan
    for index, value in enumerate(condition):
        if not value:
            continue
        if index == 0 or not condition[index - 1]:
            entry = values[index - 1] if index else np.nan
        out[index] = entry
    return out


def _soil_checks(series: NodeSeries) -> dict[str, np.ndarray]:
    soil = series.soil_pct
    low = soil if series.soil_min_pct is None else series.soil_min_pct
    high = soil if series.soil_max_pct is None else series.soil_max_pct
    before = _previous(soil)
    present = ~np.isnan(soil)
    middle = present & (soil > 0) & (soil < 100)
    same = middle & (soil == before)
    # Una sonda pegada repite `STUCK_HOURS` valores: `STUCK_HOURS - 1` igualdades seguidas.
    stuck = _run_length(same) >= STUCK_HOURS - 1
    zero = present & (soil == 0)
    # Se compara con la última lectura que llegó: una caída mientras el nodo estuvo sin
    # conexión también es de golpe.
    entry = _before_run(zero, _forward_filled(soil))
    # Un nodo recién instalado (horas sin ningún dato antes del tramo) no tiene de dónde caer:
    # un suelo real casi nunca marca 0 % exacto desde la primera lectura, y una sonda suelta sí
    # (el 25-11, `nodo-esp32-001` arrancó así y no se avisaba). Un tramo que empieza en la
    # primera hora de la ventana no cuenta: puede ser un suelo que se secó antes de ella, y
    # marcarlo como sonda suelta frenaría el riego automático justo cuando más falta hace.
    run_start = np.arange(soil.size) - _run_length(zero) + 1
    new_node = zero & np.isnan(entry) & (run_start > 0)
    fell = (entry >= DISCONNECTED_FROM_PCT) | new_node
    disconnected = (_run_length(zero) >= DISCONNECTED_HOURS) & fell
    saturated = _run_length(present & (soil >= 100)) >= SATURATED_HOURS
    wet_now = (series.rain_mm >= RAIN_EXPLAINS_MM) | series.irrigated
    explained = wet_now | _previous(wet_now, fill=False)
    change = soil - before
    rise = (change >= JUMP_PCT) & ~explained
    # Una caída a 0 % es la sonda suelta, no un salto; volver de 0 % o de 100 % tampoco cuenta.
    # Se mira la lectura más baja y la más alta de la hora, no solo el promedio: si la sonda se
    # soltó o se conectó a mitad de hora, el promedio queda en un valor intermedio que nunca se
    # midió (el 25-11, 6 lecturas en 0 % y 15 en 100 % promediaron 71,4 %).
    drop = (change <= -JUMP_PCT) & (soil > 0) & ~(low == 0)
    before_low, before_high = _previous(low), _previous(high)
    from_edge = (before_low == 0) | (before_high >= 100)
    jump = (rise | drop) & ~from_edge & ~stuck
    return {
        "soil_stuck": stuck,
        "soil_disconnected": disconnected,
        "soil_saturated": saturated,
        "soil_jump": jump,
    }


def _window_sum(values: np.ndarray) -> np.ndarray:
    """Suma de las últimas `LIGHT_WINDOW_H` horas (o las que haya) que terminan en cada hora."""
    total = np.cumsum(values, dtype=float)
    earlier = np.concatenate((np.zeros(LIGHT_WINDOW_H), total[:-LIGHT_WINDOW_H]))
    return total - earlier[: total.size]


def _light_checks(series: NodeSeries) -> dict[str, np.ndarray]:
    """LDR que no ve la luz de día, o que la ve de noche, en las últimas `LIGHT_WINDOW_H` h."""
    local_hour = (series.utc_hour + COLOMBIA_UTC_OFFSET_H) % 24
    present = ~np.isnan(series.light)
    light = np.nan_to_num(series.light, nan=0.0)
    day = np.isin(local_hour, DAY_HOURS) & present
    night = np.isin(local_hour, NIGHT_HOURS) & present
    day_hours, day_lit = _window_sum(day), _window_sum(day & (light > 0))
    night_hours, night_dark = _window_sum(night), _window_sum(night & (light < 1))
    return {
        "light_never": (day_hours >= LIGHT_MIN_HOURS) & (day_lit == 0),
        "light_at_night": (night_hours >= LIGHT_MIN_HOURS) & (night_dark == 0),
    }


def _air_check(series: NodeSeries) -> np.ndarray:
    silent = (
        ~np.isnan(series.soil_pct) & np.isnan(series.temperature_c) & np.isnan(series.humidity_pct)
    )
    return _run_length(silent) >= AIR_MISSING_HOURS


def check_series(series: NodeSeries) -> dict[str, np.ndarray]:
    """Una máscara por revisión de `CHECKS`: `True` en las horas en que se cumple."""
    checks = _soil_checks(series) | _light_checks(series)
    checks["air_sensor_missing"] = _air_check(series)
    return {name: checks[name] for name in CHECKS}
