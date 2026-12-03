"""Serie horaria de un nodo para el modelo de riego (`POST /v1/irrigation/predict`).

Reproduce la entrada de `ml/` (`docs/ml/modelos.md` §7.1 y `HourlyInputs` en
`hourly_features.py`), con la rejilla en horas en punto UTC; la inferencia la pasa a la hora
de Colombia (UTC−5, sin horario de verano), así que las horas coinciden:

- **Sensores** de la fila `h`: promedio de las lecturas en `(h − 1 h, h]`; la luz es la
  fracción de lecturas con luz. El suelo se redondea a 0,1, como en la simulación.
- **Lluvia y ET0** de la fila `h`: la observación de Open-Meteo con marca `h` (la hora que
  termina en `h`). Una hora sin observación queda en `None` y con `weather_missing`.
- **Pronóstico**, solo en la última fila: lluvia sumada y probabilidad máxima de las horas con
  marca `h … h + 23 h`, del último pronóstico emitido hasta `h`. Si no hay ninguno, o tiene
  más de `FORECAST_MAX_AGE`, la fila lleva `weather_missing` y el modelo no usa el clima de
  esa hora.
- **Riego** de la fila `h`: si se regó en `[h, h + 1 h)`, por la válvula o a mano
  (`IrrigationService.irrigation_by_hour`).

Funciones puras: el servicio junta los datos de cada dominio y aquí se arman las filas.
"""

import re
import uuid
from collections.abc import Sequence
from datetime import datetime, timedelta

from pydantic import BaseModel

from avonitor_core.domains.telemetry.schemas import HourlyReading
from avonitor_core.domains.weather.schemas import ForecastWindow, ObservedHour
from avonitor_core.domains.weather.service import forecast_is_current
from avonitor_core.utc import as_utc

from .schemas import IrrigationHour

HOUR = timedelta(hours=1)
# 720 h antes de la hora de decisión, más ella: 721 filas (`MIN_HISTORY_H` de `ml/`), con las
# que ninguna feature depende de lo que pasó antes.
HISTORY_HOURS = 720
# La simulación redondea la lectura del YL-100 a 0,1 (`modelos.md` §7.1).
SOIL_DECIMALS = 1


class HourlyInput(BaseModel):
    """Una fila de `hours` del contrato con la inferencia. `None` es un dato que no llegó."""

    hour: datetime
    soil_moisture_pct: float | None
    soil_moisture_min_pct: float | None = None
    soil_moisture_max_pct: float | None = None
    air_temperature_c: float | None
    air_humidity_pct: float | None
    light_detected: float | None
    rain_mm: float | None
    et0_mm: float | None
    forecast_24h_mm: float | None
    precipitation_probability_pct: float | None
    weather_missing: bool
    irrigated: bool


class NodeInputs(BaseModel):
    """Lo que el core envía a la inferencia para un nodo, y lo que necesitan las reglas duras.

    `readings_last_hour` es cuántas lecturas tiene la última fila y `forecast_issued_at`, la
    emisión del pronóstico usado (o `None`).
    """

    node_id: uuid.UUID
    decision_hour: datetime
    variety: str | None
    hours: list[HourlyInput]
    readings_last_hour: int
    forecast_issued_at: datetime | None

    @property
    def last(self) -> HourlyInput:
        return self.hours[-1]


def decision_hour(now: datetime) -> datetime:
    """La hora en punto UTC más reciente que no pasa de `now`."""
    return as_utc(now).replace(minute=0, second=0, microsecond=0)


def history_hours(decision: datetime) -> list[datetime]:
    """Las 721 horas de la serie, de `decision − 720 h` a `decision`."""
    return [decision - (HISTORY_HOURS - step) * HOUR for step in range(HISTORY_HOURS + 1)]


def variety_key(variety: str | None) -> str | None:
    """`crops.variety` como lo busca el catálogo de `ml/` (`Booth 8` → `booth_8`).

    Una variedad que el catálogo no tiene la trata la inferencia como antillana, la más
    sensible al frío.
    """
    if variety is None or not variety.strip():
        return None
    return re.sub(r"[\s-]+", "_", variety.strip().lower())


def build_hours(
    decision: datetime,
    readings: Sequence[HourlyReading],
    observations: Sequence[ObservedHour],
    forecast: ForecastWindow | None,
    irrigation: Sequence[IrrigationHour],
) -> list[HourlyInput]:
    """Arma las 721 filas. Lo que falte de un dominio deja su dato en `None`."""
    by_reading = {as_utc(r.hour): r for r in readings}
    by_observation = {as_utc(o.hour): o for o in observations}
    by_irrigation = {as_utc(i.hour): i.irrigated for i in irrigation}
    current = forecast_is_current(forecast, decision)
    rows = []
    for hour in history_hours(decision):
        reading = by_reading.get(hour)
        observed = by_observation.get(hour)
        is_last = hour == decision
        rows.append(
            HourlyInput(
                hour=hour,
                soil_moisture_pct=_soil(reading),
                soil_moisture_min_pct=reading.soil_moisture_min_pct if reading else None,
                soil_moisture_max_pct=reading.soil_moisture_max_pct if reading else None,
                air_temperature_c=reading.air_temperature_c if reading else None,
                air_humidity_pct=reading.air_humidity_pct if reading else None,
                light_detected=reading.light_detected if reading else None,
                rain_mm=observed.precipitation_mm if observed else None,
                et0_mm=observed.et0_mm if observed else None,
                forecast_24h_mm=forecast.precipitation_mm if is_last and current else None,
                precipitation_probability_pct=(
                    forecast.precipitation_probability_pct if is_last and current else None
                ),
                # En la última fila manda el pronóstico; en las pasadas, la observación.
                weather_missing=not current if is_last else observed is None,
                irrigated=by_irrigation.get(hour, False),
            )
        )
    return rows


def _soil(reading: HourlyReading | None) -> float | None:
    if reading is None or reading.soil_moisture_pct is None:
        return None
    return round(reading.soil_moisture_pct, SOIL_DECIMALS)
