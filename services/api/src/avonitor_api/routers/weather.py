"""Clima de una finca y salud del proveedor (`datos-api.md`). Cuándo consultar al proveedor lo
decide el core."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from avonitor_api.deps import CurrentUser, MaintainerUser, SessionDep
from avonitor_api.openapi import errors
from avonitor_core.domains.auth.service import AmbiguousFarmError, AuthService
from avonitor_core.domains.farms.service import FarmNotFoundError
from avonitor_core.domains.weather.schemas import (
    ComingForecast,
    ObservedHour,
    WeatherServiceStatus,
    WeatherToday,
)
from avonitor_core.domains.weather.service import (
    InvalidHoursRangeError,
    WeatherService,
    WeatherUnavailableError,
)
from avonitor_core.integrations.weather import WeatherProviderError

router = APIRouter(prefix="/weather", tags=["weather"])
# Sistema › Servicio climático: solo para un `admin`.
system_router = APIRouter(prefix="/system/weather-service", tags=["weather"])


class WeatherTodayResponse(WeatherToday):
    farm_id: str


class WeatherHoursResponse(BaseModel):
    """Horas observadas de la finca; una hora que no se guardó no aparece."""

    farm_id: str
    hours: list[ObservedHour]


@router.get(
    "/today",
    response_model=WeatherTodayResponse,
    summary="Clima de hoy de la finca",
    responses=errors(400, 401, 403, 404, 503),
)
def weather_today(
    user: CurrentUser,
    session: SessionDep,
    farm_id: Annotated[str | None, Query(max_length=40)] = None,
) -> WeatherTodayResponse:
    """Lluvia de las últimas 24 h y probabilidad de lluvia de las próximas 12 h.

    Sin `farm_id`, la única finca del usuario. 404 si no la ve o no tiene; 400 si ve varias
    y no dijo cuál; 503 si el proveedor no responde y no hay clima guardado.
    """
    try:
        farm = AuthService(session).visible_farm(user, farm_id)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except AmbiguousFarmError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    try:
        today = WeatherService(session).today(farm, datetime.now(UTC))
    except WeatherUnavailableError as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from error
    return WeatherTodayResponse(farm_id=farm.mqtt_farm_id, **today.model_dump())


@router.get(
    "/hours",
    response_model=WeatherHoursResponse,
    summary="Lluvia hora por hora de la finca",
    responses=errors(400, 401, 403, 404),
)
def weather_hours(
    user: CurrentUser,
    session: SessionDep,
    start: Annotated[datetime, Query(alias="from")],
    end: Annotated[datetime, Query(alias="to")],
    farm_id: Annotated[str | None, Query(max_length=40)] = None,
) -> WeatherHoursResponse:
    """Horas observadas entre `from` y `to` (hasta 8 días), para la consola. No consulta al
    proveedor: devuelve lo guardado. 404 si no ve la finca; 400 si ve varias y no dijo cuál o
    si el rango no sirve."""
    try:
        farm = AuthService(session).visible_farm(user, farm_id)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except AmbiguousFarmError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    try:
        hours = WeatherService(session).hours(farm.id, start, end)
    except InvalidHoursRangeError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    return WeatherHoursResponse(farm_id=farm.mqtt_farm_id, hours=hours)


class WeatherForecastResponse(BaseModel):
    """El pronóstico con el que decide el riego; `null` si la finca todavía no tiene."""

    farm_id: str
    forecast: ComingForecast | None


@router.get(
    "/forecast",
    response_model=WeatherForecastResponse,
    summary="Pronóstico de las próximas horas de la finca",
    responses=errors(400, 401, 403, 404),
)
def weather_forecast(
    user: CurrentUser,
    session: SessionDep,
    farm_id: Annotated[str | None, Query(max_length=40)] = None,
) -> WeatherForecastResponse:
    """Las 24 horas de pronóstico con las que el riego decide ahora, sus sumas y si todavía
    sirve. No consulta al proveedor: devuelve lo guardado. 404 si no ve la finca; 400 si ve
    varias y no dijo cuál."""
    try:
        farm = AuthService(session).visible_farm(user, farm_id)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except AmbiguousFarmError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    forecast = WeatherService(session).coming_forecast(farm.id, datetime.now(UTC))
    return WeatherForecastResponse(farm_id=farm.mqtt_farm_id, forecast=forecast)


@system_router.get(
    "",
    response_model=WeatherServiceStatus,
    summary="Salud del servicio climático",
    responses=errors(401, 403),
)
def weather_service(_: MaintainerUser, session: SessionDep) -> WeatherServiceStatus:
    """Última consulta, éxito de las últimas 24 h y las últimas consultas."""
    return WeatherService(session).service_status(datetime.now(UTC))


@system_router.post(
    "/check",
    response_model=WeatherServiceStatus,
    summary="Probar el servicio climático",
    responses=errors(401, 403, 502),
)
def check_weather_service(_: MaintainerUser, session: SessionDep) -> WeatherServiceStatus:
    """Consulta de prueba. 502 con el motivo si el proveedor falla; queda registrada igual."""
    try:
        return WeatherService(session).check_provider(datetime.now(UTC))
    except WeatherProviderError as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(error)) from error
