"""Casos de uso del clima: consultar al proveedor y guardar las horas de cada finca."""

import bisect
import logging
import math
import time
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Protocol

from sqlalchemy.orm import Session

from avonitor_core.domains.farms.schemas import FarmRead
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.integrations import weather as provider
from avonitor_core.integrations.weather import (
    PAST_DAYS,
    PROVIDER,
    WeatherHour,
    WeatherProviderError,
)
from avonitor_core.numbers import as_float
from avonitor_core.utc import as_utc

from .models import WeatherServiceCheck
from .repository import WeatherRepository
from .schemas import (
    ComingForecast,
    ForecastHour,
    ForecastWindow,
    ObservedHour,
    WeatherCheckRead,
    WeatherRefreshSummary,
    WeatherServiceStatus,
    WeatherToday,
)

logger = logging.getLogger(__name__)

HOUR = timedelta(hours=1)
# Antigüedad máxima del pronóstico con el que el riego decide (`irrigation`, `weather_missing`).
# Se consulta cada hora; tres horas toleran dos corridas fallidas seguidas.
FORECAST_MAX_AGE = timedelta(hours=3)
# Horas de pronóstico que suma el riego desde la hora de decisión (`forecast_24h_mm`).
FORECAST_HOURS = 24
# Pronóstico que se guarda en cada consulta. El riego suma las 24 horas siguientes a la hora
# de decisión con un pronóstico de hasta `FORECAST_MAX_AGE`: guardar 24 h más ese margen deja
# completas esas 24 horas sin acumular los dos días que entrega el proveedor.
STORED_FORECAST = FORECAST_HOURS * HOUR + FORECAST_MAX_AGE
DAY = timedelta(days=1)
# `hours_since_rain` y la autocalibración del modelo de riego miran hasta 30 días atrás
# (`docs/ml/modelos.md` §7). Una finca nueva, o una que pasó días sin consultarse, pide esa
# historia de una vez para no dejar huecos permanentes. Cabe en el tope de Open-Meteo
# (`MAX_PAST_DAYS`).
HISTORY_DAYS = 30
# Open-Meteo actualiza sus modelos cada hora: consultar más seguido no trae nada nuevo.
REFRESH_AFTER = timedelta(hours=1)
# `etiquetado.md` §6: `precipitation_mm` es la lluvia de las 24 h anteriores.
RAIN_WINDOW = timedelta(hours=24)
# [PROVISIONAL] Horizonte de `precipitation_probability_pct` (lo deja a esta tarjeta
# `etiquetado.md` §6). Corto, para que la lluvia de mañana no bloquee el riego de un suelo seco
# hoy: la recomendación se vuelve a calcular en cada lectura.
FORECAST_WINDOW = timedelta(hours=12)

# Sistema › Servicio climático muestra las últimas consultas y el éxito de las últimas 24 h.
RECENT_CHECKS = 10
HEALTH_WINDOW = timedelta(hours=24)
# La consulta de prueba usa Bucaramanga, centro de la zona del proyecto (Santander), para no
# depender de que exista una finca. No guarda clima.
PROBE_LATITUDE = 7.1193
PROBE_LONGITUDE = -73.1227
# La consola de la web pide hasta 7 días más una hora de margen: 8 días son 192 horas como
# mucho por consulta.
MAX_HOURS_RANGE = timedelta(days=8)


def forecast_is_current(forecast: ForecastWindow | None, decision: datetime) -> bool:
    """Hay un pronóstico emitido hasta `decision` con `FORECAST_MAX_AGE` o menos."""
    return forecast is not None and decision - as_utc(forecast.issued_at) <= FORECAST_MAX_AGE


class FetchHourly(Protocol):
    """Forma de `integrations.weather.fetch_hourly`; las pruebas pasan una falsa."""

    def __call__(
        self, latitude: float, longitude: float, *, past_days: int = PAST_DAYS
    ) -> list[WeatherHour]: ...


class WeatherUnavailableError(RuntimeError):
    """El proveedor no responde y no hay clima guardado de la finca."""


class InvalidHoursRangeError(ValueError):
    """El rango de horas pedido está invertido o pasa de `MAX_HOURS_RANGE`."""


class WeatherService:
    """Única puerta de entrada al dominio weather."""

    def __init__(self, session: Session, fetch: FetchHourly | None = None) -> None:
        self.repository = WeatherRepository(session)
        # Las fincas son de otro dominio: se leen por su servicio, no por su tabla.
        self.farms = FarmService(session)
        # Se recibe para que las pruebas no llamen a Open-Meteo. Se busca en el módulo al
        # crear el servicio, para que una prueba de la API también pueda reemplazarlo.
        self.fetch = fetch or provider.fetch_hourly

    def today(self, farm: FarmRead, now: datetime) -> WeatherToday:
        """Lluvia de las últimas 24 h y mayor probabilidad de lluvia de las próximas 12 h.

        Si la última consulta tiene más de `REFRESH_AFTER`, consulta de nuevo. Si el
        proveedor falla, responde con lo guardado; si no hay nada guardado, lanza
        `WeatherUnavailableError`.
        """
        now = as_utc(now)
        fetched_at = self.repository.last_fetched_at(farm.id, PROVIDER)
        if fetched_at is None or now - fetched_at >= REFRESH_AFTER:
            try:
                self.refresh(farm, now)
                fetched_at = now
            except WeatherProviderError as error:
                if fetched_at is None:
                    raise WeatherUnavailableError(
                        f"Sin clima de la finca {farm.mqtt_farm_id!r}: {error}"
                    ) from error
                logger.warning(
                    "Clima de %s sin actualizar desde %s: %s", farm.mqtt_farm_id, fetched_at, error
                )
        rain = self.repository.rain_between(farm.id, PROVIDER, fetched_at - RAIN_WINDOW, fetched_at)
        probability = self.repository.max_probability(
            farm.id, PROVIDER, fetched_at, fetched_at + FORECAST_WINDOW
        )
        return WeatherToday(
            date=fetched_at.date(),
            precipitation_mm=as_float(rain),
            precipitation_probability_pct=as_float(probability),
            source=PROVIDER,
            fetched_at=fetched_at,
        )

    def refresh(self, farm: FarmRead, now: datetime) -> None:
        """Consulta el clima de la finca y lo guarda. Cada consulta queda en la salud del
        servicio, también la que falla.

        Pide `PAST_DAYS` días pasados, o más si la última observación guardada es más vieja
        (ver `past_days_to_fill`). Las horas ya cumplidas se guardan como observación y se
        actualizan si el proveedor las corrige. Las futuras, hasta `STORED_FORECAST`, como
        pronóstico emitido en `now`.
        Dos consultas simultáneas de la misma finca no chocan: lo resuelve `ON CONFLICT`.
        Lanza `WeatherProviderError` si el proveedor falla.
        """
        now = as_utc(now)
        past_days = past_days_to_fill(self.repository.last_observed_at(farm.id, PROVIDER), now)
        started = time.monotonic()
        try:
            hours = self.fetch(float(farm.latitude), float(farm.longitude), past_days=past_days)
        except WeatherProviderError as error:
            self._record_check(now, _elapsed_ms(started), error)
            self.repository.save()
            raise
        latency_ms = _elapsed_ms(started)
        past = [hour for hour in hours if hour.ends_at <= now]
        coming = [hour for hour in hours if now < hour.ends_at <= now + STORED_FORECAST]
        self.repository.upsert_observations(
            [_record(farm, hour, now, "observation", None, None) for hour in past]
        )
        self.repository.insert_forecasts(
            [
                _record(farm, hour, now, "forecast", now, math.ceil((hour.ends_at - now) / HOUR))
                for hour in coming
            ]
        )
        self._record_check(now, latency_ms, None)
        self.repository.save()

    def refresh_all(self, now: datetime, since: datetime | None = None) -> WeatherRefreshSummary:
        """Refresca todas las fincas (lo corre `avonitor-refresh-weather` cada hora).

        Si el proveedor falla en una finca, queda en la salud del servicio y se sigue con
        las demás; la próxima corrida rellena sus horas (`past_days_to_fill`). Con `since`
        (el inicio de la franja, `avonitor_core.scheduling`) se salta la finca consultada desde
        entonces, porque ya la refrescó la otra copia. Se compara con el inicio de la franja y
        no con `REFRESH_AFTER`: una corrida que cae unos segundos antes de la hora no hace
        perder una hora entera a la finca.
        """
        refreshed: list[str] = []
        failed: list[str] = []
        for farm in self.farms.list_farms():
            last = self.repository.last_fetched_at(farm.id, PROVIDER)
            if since is not None and last is not None and last >= since:
                continue
            try:
                self.refresh(farm, now)
            except WeatherProviderError as error:
                logger.warning("Clima de %s sin actualizar: %s", farm.mqtt_farm_id, error)
                failed.append(farm.mqtt_farm_id)
            else:
                refreshed.append(farm.mqtt_farm_id)
        return WeatherRefreshSummary(refreshed=refreshed, failed=failed)

    def purge_old_forecasts(self, now: datetime, retention_days: int) -> int:
        """Borra los pronósticos emitidos hace más de `retention_days` días (P-30) y devuelve
        cuántos borró. Con 0 no borra nada.

        Cada consulta deja ~27 filas de pronóstico por finca. El core solo lee el último
        vigente a la hora de decisión (`forecast_at`, riego) y `ml/` entrena con el clima que
        descarga aparte, así que los viejos no se usan. Las observaciones son el clima que
        ocurrió y se conservan siempre.
        """
        if retention_days <= 0:
            return 0
        removed = self.repository.delete_forecasts_issued_before(
            as_utc(now) - timedelta(days=retention_days)
        )
        self.repository.save()
        return removed

    def observed_hours(
        self, farm_id: uuid.UUID, first_hour: datetime, last_hour: datetime
    ) -> list[ObservedHour]:
        """Horas observadas de la finca con marca en `[first_hour, last_hour]`. Una hora que
        no se guardó no aparece."""
        rows = self.repository.observations_between(
            farm_id, PROVIDER, as_utc(first_hour), as_utc(last_hour)
        )
        return [
            ObservedHour(hour=hour, precipitation_mm=as_float(rain), et0_mm=as_float(et0))
            for hour, rain, et0 in rows
        ]

    def hours(self, farm_id: uuid.UUID, start: datetime, end: datetime) -> list[ObservedHour]:
        """Lluvia hora por hora de la finca entre `start` y `end`, para la línea de tiempo de
        la consola. Lanza `InvalidHoursRangeError` si el rango está invertido o es largo."""
        start, end = as_utc(start), as_utc(end)
        if start > end:
            raise InvalidHoursRangeError("La fecha inicial es posterior a la final")
        if end - start > MAX_HOURS_RANGE:
            raise InvalidHoursRangeError(f"El rango no puede pasar de {MAX_HOURS_RANGE.days} días")
        return self.observed_hours(farm_id, start, end)

    def forecast_at(
        self, farm_id: uuid.UUID, issued_until: datetime, first_hour: datetime, hours: int
    ) -> ForecastWindow | None:
        """El último pronóstico emitido hasta `issued_until` para las `hours` horas con marca
        desde `first_hour`. `None` si la finca no tiene ninguno hasta entonces.

        Es el pronóstico que estaba vigente en ese momento, no el último guardado: así lo
        arma `ml/` (`docs/ml/modelos.md` §7.1).
        """
        issued_at = self.repository.last_forecast_issued_at(farm_id, PROVIDER, as_utc(issued_until))
        if issued_at is None:
            return None
        start = as_utc(first_hour)
        rain, probability, count = self.repository.forecast_totals(
            farm_id, PROVIDER, issued_at, start, start + (hours - 1) * HOUR
        )
        return ForecastWindow(
            issued_at=issued_at,
            precipitation_mm=as_float(rain),
            precipitation_probability_pct=as_float(probability),
            hours=count,
        )

    def coming_forecast(self, farm_id: uuid.UUID, now: datetime) -> ComingForecast | None:
        """El pronóstico con el que el riego decide en la hora de `now`, hora por hora.

        Es el de `forecast_at` en la hora en punto (la de decisión): el último emitido hasta
        ella y sus `FORECAST_HOURS` horas. Sus sumas son las que recibe el modelo. `None` si
        la finca no tiene pronóstico. No consulta al proveedor.
        """
        decision = as_utc(now).replace(minute=0, second=0, microsecond=0)
        window = self.forecast_at(farm_id, decision, decision, FORECAST_HOURS)
        if window is None:
            return None
        rows = self.repository.forecast_hours(
            farm_id, PROVIDER, window.issued_at, decision, decision + (FORECAST_HOURS - 1) * HOUR
        )
        return ComingForecast(
            window=window,
            current=forecast_is_current(window, decision),
            hours=[
                ForecastHour(
                    hour=hour,
                    precipitation_mm=as_float(rain),
                    precipitation_probability_pct=as_float(probability),
                    et0_mm=as_float(et0),
                )
                for hour, rain, probability, et0 in rows
            ],
        )

    def forecasts_by_hour(
        self, farm_id: uuid.UUID, first_hour: datetime, last_hour: datetime, hours: int
    ) -> dict[datetime, ForecastWindow | None]:
        """`forecast_at(farm_id, h, h, hours)` para cada hora en punto `h` de `first_hour` a
        `last_hour` (las dos incluidas), con dos consultas en vez de dos por hora.

        Sirve para exportar un periodo largo (RF-22): un mes son 744 horas, y contra la base
        gestionada dos consultas por hora tardarían minutos.
        """
        first, last = as_utc(first_hour), as_utc(last_hour)
        steps = int((last - first) / HOUR)
        grid = [first + step * HOUR for step in range(steps + 1)]
        before = self.repository.last_forecast_issued_at(farm_id, PROVIDER, first)
        later = self.repository.forecast_issues_between(farm_id, PROVIDER, first, last)
        issues = sorted({*later, *([] if before is None else [before])})
        chosen = {hour: _last_issue(issues, hour) for hour in grid}
        rows = self.repository.forecast_rows(
            farm_id,
            PROVIDER,
            {issue for issue in chosen.values() if issue is not None},
            first,
            last + (hours - 1) * HOUR,
        )
        by_issue: dict[datetime, dict[datetime, tuple[Decimal | None, Decimal | None]]] = {}
        for issued_at, hour, rain, probability in rows:
            by_issue.setdefault(issued_at, {})[hour] = (rain, probability)
        windows: dict[datetime, ForecastWindow | None] = {}
        for hour, issued_at in chosen.items():
            if issued_at is None:
                windows[hour] = None
                continue
            values = [by_issue.get(issued_at, {}).get(hour + step * HOUR) for step in range(hours)]
            present = [value for value in values if value is not None]
            rains = [rain for rain, _ in present if rain is not None]
            chances = [chance for _, chance in present if chance is not None]
            windows[hour] = ForecastWindow(
                issued_at=issued_at,
                precipitation_mm=as_float(sum(rains)) if rains else None,
                precipitation_probability_pct=as_float(max(chances)) if chances else None,
                hours=len(present),
            )
        return windows

    def service_status(self, now: datetime) -> WeatherServiceStatus:
        """Estado del proveedor según las consultas guardadas."""
        checks = self.repository.recent_checks(PROVIDER, RECENT_CHECKS)
        total, ok = self.repository.check_counts_since(PROVIDER, as_utc(now) - HEALTH_WINDOW)
        return WeatherServiceStatus(
            provider=PROVIDER,
            status=checks[0].status if checks else None,
            last_success_at=self.repository.last_success_at(PROVIDER),
            success_rate_24h_pct=round(100 * ok / total, 1) if total else None,
            checks=[
                WeatherCheckRead(
                    at=as_utc(check.checked_at),
                    status=check.status,
                    latency_ms=check.latency_ms,
                    detail=check.detail,
                )
                for check in checks
            ],
        )

    def check_provider(self, now: datetime) -> WeatherServiceStatus:
        """Consulta de prueba desde Sistema. Queda en la salud del servicio, pero no guarda
        clima. Lanza `WeatherProviderError` (ya registrado) si el proveedor falla."""
        now = as_utc(now)
        started = time.monotonic()
        try:
            self.fetch(PROBE_LATITUDE, PROBE_LONGITUDE)
        except WeatherProviderError as error:
            self._record_check(now, _elapsed_ms(started), error)
            self.repository.save()
            raise
        self._record_check(now, _elapsed_ms(started), None)
        self.repository.save()
        return self.service_status(now)

    def _record_check(
        self, now: datetime, latency_ms: int, error: WeatherProviderError | None
    ) -> None:
        self.repository.add(
            WeatherServiceCheck(
                provider=PROVIDER,
                checked_at=now,
                status="ok" if error is None else "error",
                latency_ms=latency_ms,
                detail=None if error is None else str(error),
            )
        )


def past_days_to_fill(last_observed_at: datetime | None, now: datetime) -> int:
    """Días pasados que hay que pedir para cubrir desde la última observación guardada.

    Open-Meteo cuenta `past_days` desde la medianoche UTC de hoy. Con un hueco de hasta
    `PAST_DAYS` basta lo normal; uno mayor se cubre hasta `HISTORY_DAYS`, y una finca sin
    observaciones pide toda esa historia. Lo más viejo no lo usa el modelo.
    """
    if last_observed_at is None:
        return HISTORY_DAYS
    midnight = as_utc(now).replace(hour=0, minute=0, second=0, microsecond=0)
    needed = math.ceil((midnight - as_utc(last_observed_at)) / DAY)
    return max(PAST_DAYS, min(needed, HISTORY_DAYS))


def _elapsed_ms(started: float) -> int:
    return round((time.monotonic() - started) * 1000)


def _record(
    farm: FarmRead,
    hour: WeatherHour,
    now: datetime,
    record_type: str,
    issued_at: datetime | None,
    horizon_h: int | None,
) -> dict[str, Any]:
    # `id` va explícito: un `INSERT` de varias filas no pasa por el `default` del ORM.
    return {
        "id": uuid.uuid4(),
        "farm_id": farm.id,
        "record_type": record_type,
        "source": PROVIDER,
        "observed_at": hour.ends_at,
        "forecast_issued_at": issued_at,
        "forecast_horizon_h": horizon_h,
        "fetched_at": now,
        "temperature_c": _decimal(hour.temperature_c),
        "air_humidity_pct": _decimal(hour.air_humidity_pct),
        "precipitation_mm": _decimal(hour.precipitation_mm),
        "precipitation_probability_pct": _decimal(hour.precipitation_probability_pct),
        "wind_speed_ms": _decimal(hour.wind_speed_ms),
        "et0_mm": _decimal(hour.et0_mm),
    }


def _decimal(value: float | None) -> Decimal | None:
    # Por texto, para que 0.1 quede 0.1 y no su aproximación binaria.
    return None if value is None else Decimal(str(value))


def _last_issue(issues: list[datetime], moment: datetime) -> datetime | None:
    """La última emisión de `issues` (ordenadas) hecha hasta `moment`."""
    position = bisect.bisect_right(issues, moment)
    return issues[position - 1] if position else None
