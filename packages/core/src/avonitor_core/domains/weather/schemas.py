"""Lo que sale del dominio weather."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

CheckStatus = Literal["ok", "error"]


class WeatherToday(BaseModel):
    """Las dos variables de clima del modelo de riego (`ml/configs/irrigation.yaml`).

    Se calculan sobre la última consulta al proveedor (`fetched_at`), no sobre la hora de la
    petición: si el proveedor estuvo caído, los valores son los de ese momento y la web ve la
    antigüedad en `fetched_at`.
    """

    date: date
    precipitation_mm: float | None
    precipitation_probability_pct: float | None
    source: str
    fetched_at: datetime


class WeatherRefreshSummary(BaseModel):
    """Resultado de refrescar todas las fincas: sus `mqtt_farm_id` según cómo les fue."""

    refreshed: list[str]
    failed: list[str]


class WeatherCheckRead(BaseModel):
    """Una consulta al proveedor. `detail` solo viene si falló."""

    at: datetime
    status: CheckStatus
    latency_ms: int | None
    detail: str | None


class WeatherServiceStatus(BaseModel):
    """Salud del proveedor para Sistema › Servicio climático.

    `status` es el de la última consulta. Sin consultas, `status` y `success_rate_24h_pct`
    valen `None`: no hay con qué decir si funciona.
    """

    provider: str
    status: CheckStatus | None
    last_success_at: datetime | None
    success_rate_24h_pct: float | None
    checks: list[WeatherCheckRead]


class ObservedHour(BaseModel):
    """Una hora observada de la finca. `hour` es la marca del final de la hora (Open-Meteo)."""

    hour: datetime
    precipitation_mm: float | None
    et0_mm: float | None


class ForecastWindow(BaseModel):
    """Lo que dijo un pronóstico para un tramo de horas.

    `precipitation_mm` es la lluvia sumada y `precipitation_probability_pct` la mayor
    probabilidad de esas horas; `hours` es cuántas de ellas traía el pronóstico.
    """

    issued_at: datetime
    precipitation_mm: float | None
    precipitation_probability_pct: float | None
    hours: int


class ForecastHour(BaseModel):
    """Una hora pronosticada. `hour` es su marca, como en `ObservedHour`."""

    hour: datetime
    precipitation_mm: float | None
    precipitation_probability_pct: float | None
    et0_mm: float | None


class ComingForecast(BaseModel):
    """El pronóstico con el que decide el riego, con sus horas.

    `window` son las sumas que recibe el modelo; `current` dice si todavía lo usa: con más de
    `FORECAST_MAX_AGE`, el modelo decide sin clima (`weather_missing`).
    """

    window: ForecastWindow
    current: bool
    hours: list[ForecastHour]
