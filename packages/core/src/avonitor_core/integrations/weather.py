"""Cliente de clima (Open-Meteo): clima por hora de unas coordenadas, sin clave de API.

Open-Meteo resume cada hora en la marca de su final: la de las 14:00 es la lluvia que cayó
entre las 13:00 y las 14:00, y su probabilidad es la de llover en esa hora.
"""

from datetime import UTC, datetime

import httpx
from pydantic import BaseModel, Field, ValidationError

from avonitor_core.config import settings

PROVIDER = "open-meteo"
# El modelo de riego usa lluvia y ET0 de las últimas 72 h (`ml/configs/irrigation.yaml`):
# tres días pasados las cubren en cada consulta, y si una falla, la siguiente rellena las
# horas que faltaron. Dos días de pronóstico cubren las próximas horas aunque se consulte cerca
# de la medianoche UTC.
PAST_DAYS = 3
# Tope de `past_days` según la documentación de Open-Meteo (la API acepta hoy hasta 93).
MAX_PAST_DAYS = 92
FORECAST_DAYS = 2
# Lo que tarda una consulta normal es menos de 1 s; más de 10 s se trata como caída.
TIMEOUT_S = 10.0
# Lo que se guarda del error del proveedor, para no llenar el registro de salud.
MAX_DETAIL_CHARS = 300

_HOURLY = (
    "precipitation",
    "precipitation_probability",
    "temperature_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    # Evapotranspiración de referencia FAO-56 de la hora, en mm (`hourly_units` de la API).
    "et0_fao_evapotranspiration",
)


class WeatherProviderError(RuntimeError):
    """Open-Meteo no respondió, respondió con error o con un formato inesperado."""


class WeatherHour(BaseModel):
    """Una hora del proveedor. `ends_at` es el final de la hora que resume, en UTC."""

    ends_at: datetime
    precipitation_mm: float | None = Field(default=None, ge=0)
    precipitation_probability_pct: float | None = Field(default=None, ge=0, le=100)
    temperature_c: float | None = None
    air_humidity_pct: float | None = Field(default=None, ge=0, le=100)
    wind_speed_ms: float | None = Field(default=None, ge=0)
    et0_mm: float | None = Field(default=None, ge=0)


class _Hourly(BaseModel):
    time: list[int]
    precipitation: list[float | None]
    precipitation_probability: list[float | None]
    temperature_2m: list[float | None]
    relative_humidity_2m: list[float | None]
    wind_speed_10m: list[float | None]
    et0_fao_evapotranspiration: list[float | None]


class _Forecast(BaseModel):
    hourly: _Hourly


def fetch_hourly(
    latitude: float,
    longitude: float,
    client: httpx.Client | None = None,
    *,
    past_days: int = PAST_DAYS,
) -> list[WeatherHour]:
    """Horas de los `past_days` días anteriores (desde la medianoche UTC) y de los dos
    siguientes. Lanza `WeatherProviderError`.

    `client` existe para las pruebas: sin él se abre uno con `TIMEOUT_S`.
    """
    if not 0 <= past_days <= MAX_PAST_DAYS:
        raise ValueError(f"past_days debe estar entre 0 y {MAX_PAST_DAYS}: {past_days}")
    params: dict[str, str | int | float] = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": ",".join(_HOURLY),
        "past_days": past_days,
        "forecast_days": FORECAST_DAYS,
        "timezone": "GMT",
        "timeformat": "unixtime",
        "wind_speed_unit": "ms",
    }
    try:
        if client is None:
            with httpx.Client(timeout=TIMEOUT_S) as own_client:
                response = own_client.get(settings.weather_base_url, params=params)
        else:
            response = client.get(settings.weather_base_url, params=params)
    except httpx.HTTPError as error:
        raise WeatherProviderError(_short(f"Sin respuesta de {PROVIDER}: {error!r}")) from error
    if response.is_error:
        detail = f"{PROVIDER} respondió {response.status_code}: {response.text}"
        raise WeatherProviderError(_short(detail))
    try:
        hourly = _Forecast.model_validate_json(response.content).hourly
        return _hours(hourly)
    # `datetime.fromtimestamp` lanza OverflowError u OSError (según la plataforma) con una
    # hora fuera de rango; también es una respuesta inesperada y debe quedar en la salud.
    except (ValidationError, ValueError, OverflowError, OSError) as error:
        detail = f"Respuesta inesperada de {PROVIDER}: {error}"
        raise WeatherProviderError(_short(detail)) from error


def _hours(hourly: _Hourly) -> list[WeatherHour]:
    columns = [
        hourly.precipitation,
        hourly.precipitation_probability,
        hourly.temperature_2m,
        hourly.relative_humidity_2m,
        hourly.wind_speed_10m,
        hourly.et0_fao_evapotranspiration,
    ]
    if any(len(column) != len(hourly.time) for column in columns):
        raise ValueError("las series por hora no tienen el mismo largo")
    return [
        WeatherHour(
            ends_at=datetime.fromtimestamp(moment, UTC),
            precipitation_mm=rain,
            precipitation_probability_pct=probability,
            temperature_c=temperature,
            air_humidity_pct=humidity,
            wind_speed_ms=wind,
            et0_mm=et0,
        )
        for moment, rain, probability, temperature, humidity, wind, et0 in zip(
            hourly.time, *columns, strict=True
        )
    ]


def _short(detail: str) -> str:
    return detail[:MAX_DETAIL_CHARS]
