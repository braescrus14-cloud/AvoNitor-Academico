"""Dataset horario de un nodo para exportar en CSV (RF-22).

Cada fila es una hora en punto UTC `h`, armada con el mismo criterio que la serie que el core
envía a la inferencia (`inputs`), para que `ml/` entrene con datos reales iguales a los que el
modelo ve en producción:

- **Sensores:** promedio de las lecturas en `(h − 1 h, h]`, sin redondear (la inferencia
  redondea el suelo a 0,1); la luz es la fracción con luz. `readings` dice cuántas llegaron.
- **Lluvia y ET0 observadas:** la observación de Open-Meteo con marca `h`.
- **Pronóstico:** lluvia sumada y probabilidad máxima de las 24 h desde `h`, del último
  pronóstico emitido hasta `h`, solo si tiene `FORECAST_MAX_AGE` o menos; si no,
  `weather_missing` y las dos columnas vacías.
- **Riego:** si se regó en `[h, h + 1 h)` (también a mano) y cuántos segundos; un riego a
  mano sin duración marca la hora sin sumar segundos (`history`).

No lleva etiqueta: el sistema no sabe si regar era lo correcto. `ml/` deriva de estas columnas
las variables de ventana de `ml/configs/irrigation.yaml` (`temporal_features`).
"""

from collections.abc import Mapping, Sequence
from datetime import datetime

from pydantic import BaseModel

from avonitor_core.domains.telemetry.schemas import HourlyReading
from avonitor_core.domains.weather.schemas import ForecastWindow, ObservedHour
from avonitor_core.domains.weather.service import forecast_is_current
from avonitor_core.utc import as_utc

from .schemas import IrrigationHour

# Orden de las columnas del CSV. Las seis `features` de `ml/configs/irrigation.yaml` van con
# su nombre; `precipitation_mm` es la lluvia observada en la hora.
DATASET_COLUMNS = (
    "hour",
    "readings",
    "soil_moisture_pct",
    "air_temperature_c",
    "air_humidity_pct",
    "light_detected",
    "precipitation_mm",
    "et0_mm",
    "forecast_precipitation_24h_mm",
    "precipitation_probability_pct",
    "weather_missing",
    "irrigated",
    "irrigated_s",
)


class DatasetRow(BaseModel):
    """Una hora del dataset. `None` es un dato que no llegó, nunca un cero."""

    hour: datetime
    readings: int
    soil_moisture_pct: float | None
    air_temperature_c: float | None
    air_humidity_pct: float | None
    light_detected: float | None
    precipitation_mm: float | None
    et0_mm: float | None
    forecast_precipitation_24h_mm: float | None
    precipitation_probability_pct: float | None
    weather_missing: bool
    irrigated: bool
    irrigated_s: int


def build_rows(
    readings: Sequence[HourlyReading],
    observations: Sequence[ObservedHour],
    forecasts: Mapping[datetime, ForecastWindow | None],
    irrigation: Sequence[IrrigationHour],
) -> list[DatasetRow]:
    """Una fila por cada hora de `readings`, que trae la rejilla completa (sin huecos)."""
    by_observation = {as_utc(o.hour): o for o in observations}
    by_irrigation = {as_utc(i.hour): i for i in irrigation}
    rows = []
    for reading in readings:
        hour = as_utc(reading.hour)
        observed = by_observation.get(hour)
        forecast = forecasts.get(hour)
        current = forecast if forecast_is_current(forecast, hour) else None
        watered = by_irrigation.get(hour)
        rows.append(
            DatasetRow(
                hour=hour,
                readings=reading.readings,
                soil_moisture_pct=reading.soil_moisture_pct,
                air_temperature_c=reading.air_temperature_c,
                air_humidity_pct=reading.air_humidity_pct,
                light_detected=reading.light_detected,
                precipitation_mm=observed.precipitation_mm if observed else None,
                et0_mm=observed.et0_mm if observed else None,
                forecast_precipitation_24h_mm=current.precipitation_mm if current else None,
                precipitation_probability_pct=(
                    current.precipitation_probability_pct if current else None
                ),
                weather_missing=current is None,
                irrigated=watered.irrigated if watered else False,
                irrigated_s=watered.irrigated_s if watered else 0,
            )
        )
    return rows
