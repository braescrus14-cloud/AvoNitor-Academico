from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from avonitor_core.domains.farms.schemas import FarmCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.weather.models import WeatherRecord, WeatherServiceCheck
from avonitor_core.domains.weather.service import (
    FORECAST_HOURS,
    FORECAST_MAX_AGE,
    HISTORY_DAYS,
    STORED_FORECAST,
    InvalidHoursRangeError,
    WeatherService,
    WeatherUnavailableError,
    past_days_to_fill,
)
from avonitor_core.integrations.weather import PAST_DAYS, WeatherHour, WeatherProviderError

NOW = datetime(2026, 11, 19, 14, 30, tzinfo=UTC)
HOUR = timedelta(hours=1)


@pytest.fixture
def farm(session):
    return FarmService(session).create_farm(
        FarmCreate(
            mqtt_farm_id="finca-uts",
            name="Finca UTS",
            municipality="Bucaramanga, Santander",
            latitude=Decimal("7.1193"),
            longitude=Decimal("-73.1227"),
        )
    )


def hours_around(
    now: datetime, rain_mm: float = 0.5, et0_mm: float | None = 0.2
) -> list[WeatherHour]:
    """Horas en punto desde 3 h antes de `now` hasta 2 días después."""
    start = now.replace(minute=0) - 2 * HOUR
    return [
        WeatherHour(
            ends_at=start + step * HOUR,
            precipitation_mm=rain_mm,
            precipitation_probability_pct=40,
            temperature_c=24.0,
            et0_mm=et0_mm,
        )
        for step in range(48)
    ]


def fake_fetch(
    hours: list[WeatherHour], calls: list | None = None, past_days_asked: list | None = None
):
    def fetch(latitude: float, longitude: float, *, past_days: int = 3) -> list[WeatherHour]:
        if calls is not None:
            calls.append((latitude, longitude))
        if past_days_asked is not None:
            past_days_asked.append(past_days)
        return hours

    return fetch


def records(session, record_type: str) -> list[WeatherRecord]:
    query = select(WeatherRecord).where(WeatherRecord.record_type == record_type)
    return list(session.scalars(query.order_by(WeatherRecord.observed_at)))


def test_past_hours_are_observations_and_the_next_day_is_forecast(session, farm):
    calls: list = []
    WeatherService(session, fake_fetch(hours_around(NOW), calls)).refresh(farm, NOW)
    assert calls == [(7.1193, -73.1227)]
    observed = records(session, "observation")
    assert len(observed) == 3
    assert all(r.forecast_issued_at is None and r.forecast_horizon_h is None for r in observed)
    forecast = records(session, "forecast")
    assert len(forecast) == STORED_FORECAST // HOUR
    assert (forecast[0].forecast_horizon_h, forecast[-1].forecast_horizon_h) == (
        1,
        STORED_FORECAST // HOUR,
    )
    assert forecast[0].precipitation_probability_pct == Decimal("40")
    assert {r.et0_mm for r in observed + forecast} == {Decimal("0.2")}
    check = session.scalar(select(WeatherServiceCheck))
    assert (check.provider, check.status, check.detail) == ("open-meteo", "ok", None)
    assert check.latency_ms >= 0


def test_a_new_query_corrects_observations_and_adds_a_new_forecast(session, farm):
    WeatherService(session, fake_fetch(hours_around(NOW))).refresh(farm, NOW)
    later = NOW + HOUR
    corrected = hours_around(NOW, rain_mm=2.0, et0_mm=0.35)
    WeatherService(session, fake_fetch(corrected)).refresh(farm, later)
    observed = records(session, "observation")
    assert len(observed) == 4
    assert {r.precipitation_mm for r in observed} == {Decimal("2.0")}
    assert {r.et0_mm for r in observed} == {Decimal("0.35")}
    issued = {r.forecast_issued_at.replace(tzinfo=UTC) for r in records(session, "forecast")}
    assert issued == {NOW, later}


def test_a_failed_query_is_recorded_and_stores_no_weather(session, farm):
    def failing(latitude: float, longitude: float, *, past_days: int = 3) -> list[WeatherHour]:
        raise WeatherProviderError("open-meteo respondió 502: Bad Gateway")

    with pytest.raises(WeatherProviderError):
        WeatherService(session, failing).refresh(farm, NOW)
    check = session.scalar(select(WeatherServiceCheck))
    assert (check.status, check.detail) == ("error", "open-meteo respondió 502: Bad Gateway")
    assert session.scalar(select(WeatherRecord)) is None


def test_an_hour_saved_meanwhile_by_another_query_does_not_break_the_refresh(session, farm):
    # Dos peticiones simultáneas de la misma finca: la otra guarda la misma hora entre la
    # consulta al proveedor y el guardado de esta. Antes chocaba con el índice único, la
    # petición daba 500 y el rollback se llevaba también la fila de salud.
    observed_at = NOW.replace(minute=0)
    other = WeatherService(session, fake_fetch(hours_around(NOW)))

    def fetch_while_other_saves(
        latitude: float, longitude: float, *, past_days: int = 3
    ) -> list[WeatherHour]:
        other.refresh(farm, NOW)
        return hours_around(NOW, rain_mm=2.0)

    WeatherService(session, fetch_while_other_saves).refresh(farm, NOW)
    observed = records(session, "observation")
    assert len(observed) == 3
    assert {r.precipitation_mm for r in observed} == {Decimal("2.0")}
    assert [r.observed_at.replace(tzinfo=UTC) for r in observed][-1] == observed_at
    assert len(records(session, "forecast")) == STORED_FORECAST // HOUR
    statuses = session.scalars(select(WeatherServiceCheck.status)).all()
    assert statuses == ["ok", "ok"]


def test_three_past_days_twice_store_each_hour_once(session, farm):
    # Cada consulta trae de nuevo las 72 h pasadas: el upsert las corrige sin duplicarlas.
    start = NOW.replace(minute=0)
    hours = [hour(start - step * HOUR, rain_mm=0.1) for step in range(72)]
    WeatherService(session, fake_fetch(hours)).refresh(farm, NOW)
    WeatherService(session, fake_fetch(hours)).refresh(farm, NOW + HOUR)
    assert len(records(session, "observation")) == 72


def stored_observation(session, farm, observed_at: datetime) -> None:
    session.add(
        WeatherRecord(
            farm_id=farm.id,
            record_type="observation",
            source="open-meteo",
            observed_at=observed_at,
            fetched_at=observed_at,
        )
    )
    session.commit()


def test_a_farm_without_weather_asks_for_the_whole_history(session, farm):
    asked: list = []
    WeatherService(session, fake_fetch(hours_around(NOW), past_days_asked=asked)).refresh(farm, NOW)
    assert asked == [HISTORY_DAYS]


@pytest.mark.parametrize(
    ("last_observed", "expected"),
    [
        (NOW - HOUR, PAST_DAYS),
        (NOW.replace(hour=0, minute=0) - 3 * timedelta(days=1), PAST_DAYS),
        (NOW - 10 * timedelta(days=1), 10),
        (NOW - 60 * timedelta(days=1), HISTORY_DAYS),
    ],
    ids=["al-dia", "hueco-de-3-dias", "hueco-de-10-dias", "hueco-de-60-dias"],
)
def test_the_past_days_asked_cover_the_gap_up_to_the_history(
    session, farm, last_observed, expected
):
    stored_observation(session, farm, last_observed)
    asked: list = []
    WeatherService(session, fake_fetch([], past_days_asked=asked)).refresh(farm, NOW)
    assert asked == [expected]


def test_past_days_reach_the_last_stored_hour():
    # Open-Meteo empieza `past_days` días antes de la medianoche UTC de hoy.
    # Pedir un día menos dejaría sin guardar las horas siguientes a la última.
    last = datetime(2026, 11, 9, 23, tzinfo=UTC)
    midnight = NOW.replace(hour=0, minute=0)
    days = past_days_to_fill(last, NOW)
    assert midnight - days * timedelta(days=1) <= last < midnight - (days - 1) * timedelta(days=1)


def hour(ends_at: datetime, rain_mm: float = 0.0, probability: float = 0.0) -> WeatherHour:
    return WeatherHour(
        ends_at=ends_at, precipitation_mm=rain_mm, precipitation_probability_pct=probability
    )


def test_today_is_the_rain_of_the_last_day_and_the_highest_chance_of_the_next_12_hours(
    session, farm
):
    start = NOW.replace(minute=0)
    hours = [
        hour(start - 25 * HOUR, rain_mm=10.0),
        hour(start - HOUR, rain_mm=1.5),
        hour(start, rain_mm=0.5),
        hour(start + 12 * HOUR, probability=50),
        hour(start + 13 * HOUR, probability=90),
    ]
    today = WeatherService(session, fake_fetch(hours)).today(farm, NOW)
    assert (today.precipitation_mm, today.precipitation_probability_pct) == (2.0, 50.0)
    assert (today.fetched_at, today.date, today.source) == (NOW, NOW.date(), "open-meteo")


def test_hours_are_the_observed_rain_of_the_range_without_the_forecast(session, farm):
    start = NOW.replace(minute=0)
    hours = [
        hour(start - 2 * HOUR, rain_mm=3.0),
        hour(start - HOUR, rain_mm=0.0),
        hour(start, rain_mm=1.2),
        hour(start + HOUR, rain_mm=8.0, probability=90),
    ]
    service = WeatherService(session, fake_fetch(hours))
    service.refresh(farm, NOW)
    observed = service.hours(farm.id, start - HOUR, start + 3 * HOUR)
    assert [(item.hour, item.precipitation_mm) for item in observed] == [
        (start - HOUR, 0.0),
        (start, 1.2),
    ]


@pytest.mark.parametrize(
    ("start", "end"),
    [(NOW, NOW - HOUR), (NOW - timedelta(days=8) - HOUR, NOW)],
    ids=["invertido", "más de 8 días"],
)
def test_hours_reject_an_inverted_or_too_long_range(session, farm, start, end):
    with pytest.raises(InvalidHoursRangeError):
        WeatherService(session).hours(farm.id, start, end)


def test_today_asks_the_provider_at_most_once_an_hour(session, farm):
    calls: list = []
    service = WeatherService(session, fake_fetch(hours_around(NOW), calls))
    service.today(farm, NOW)
    service.today(farm, NOW + 59 * timedelta(minutes=1))
    assert len(calls) == 1
    assert service.today(farm, NOW + HOUR).fetched_at == NOW + HOUR
    assert len(calls) == 2


def test_today_falls_back_to_stored_weather_when_the_provider_fails(session, farm):
    def failing(latitude: float, longitude: float, *, past_days: int = 3) -> list[WeatherHour]:
        raise WeatherProviderError("Sin respuesta de open-meteo")

    stored = WeatherService(session, fake_fetch(hours_around(NOW))).today(farm, NOW)
    later = WeatherService(session, failing).today(farm, NOW + 3 * HOUR)
    assert later == stored
    statuses = list(session.scalars(select(WeatherServiceCheck.status)))
    assert statuses == ["ok", "error"]


def test_today_without_provider_or_stored_weather_is_unavailable(session, farm):
    def failing(latitude: float, longitude: float, *, past_days: int = 3) -> list[WeatherHour]:
        raise WeatherProviderError("Sin respuesta de open-meteo")

    with pytest.raises(WeatherUnavailableError, match="finca-uts"):
        WeatherService(session, failing).today(farm, NOW)


def check(at: datetime, status: str = "ok", detail: str | None = None) -> WeatherServiceCheck:
    return WeatherServiceCheck(
        provider="open-meteo", checked_at=at, status=status, latency_ms=300, detail=detail
    )


def test_service_status_without_checks_says_nothing(session):
    status = WeatherService(session).service_status(NOW)
    assert (status.status, status.last_success_at, status.success_rate_24h_pct) == (
        None,
        None,
        None,
    )
    assert status.checks == []


def test_service_status_sums_up_the_last_day_and_lists_the_latest_checks(session):
    old_success = check(NOW - 30 * HOUR)
    session.add_all(
        [old_success]
        + [check(NOW - step * HOUR) for step in range(1, 12)]
        + [check(NOW - 30 * timedelta(minutes=1), "error", "open-meteo respondió 502")]
    )
    session.commit()
    status = WeatherService(session).service_status(NOW)
    assert (status.status, status.checks[0].detail) == ("error", "open-meteo respondió 502")
    assert len(status.checks) == 10
    assert status.success_rate_24h_pct == round(100 * 11 / 12, 1)
    assert status.last_success_at == NOW - HOUR


def test_provider_check_is_recorded_without_storing_weather(session):
    calls: list = []
    status = WeatherService(session, fake_fetch(hours_around(NOW), calls)).check_provider(NOW)
    assert calls == [(7.1193, -73.1227)]
    assert (status.status, status.last_success_at) == ("ok", NOW)
    assert session.scalar(select(WeatherRecord)) is None


def test_failed_provider_check_is_recorded_and_raised(session):
    def failing(latitude: float, longitude: float, *, past_days: int = 3) -> list[WeatherHour]:
        raise WeatherProviderError("Sin respuesta de open-meteo")

    service = WeatherService(session, failing)
    with pytest.raises(WeatherProviderError):
        service.check_provider(NOW)
    assert service.service_status(NOW).checks[0].status == "error"


def second_farm(session):
    return FarmService(session).create_farm(
        FarmCreate(
            mqtt_farm_id="finca-lebrija",
            name="Finca Lebrija",
            municipality="Lebrija, Santander",
            latitude=Decimal("7.1131"),
            longitude=Decimal("-73.2181"),
        )
    )


def test_refresh_all_stores_the_weather_of_every_farm(session, farm):
    other = second_farm(session)
    calls: list = []
    summary = WeatherService(session, fake_fetch(hours_around(NOW), calls)).refresh_all(NOW)
    assert sorted(summary.refreshed) == ["finca-lebrija", "finca-uts"]
    assert summary.failed == []
    assert sorted(calls) == sorted([(7.1193, -73.1227), (7.1131, -73.2181)])
    farms = {r.farm_id for r in records(session, "observation")}
    assert farms == {farm.id, other.id}


def test_refresh_all_goes_on_when_the_provider_fails_for_one_farm(session, farm):
    second_farm(session)

    def failing_for_lebrija(
        latitude: float, longitude: float, *, past_days: int = 3
    ) -> list[WeatherHour]:
        if longitude == -73.2181:
            raise WeatherProviderError("open-meteo respondió 502: Bad Gateway")
        return hours_around(NOW)

    summary = WeatherService(session, failing_for_lebrija).refresh_all(NOW)
    assert (summary.refreshed, summary.failed) == (["finca-uts"], ["finca-lebrija"])
    assert {r.farm_id for r in records(session, "observation")} == {farm.id}
    statuses = sorted(session.scalars(select(WeatherServiceCheck.status)))
    assert statuses == ["error", "ok"]


def test_observed_hours_bring_rain_and_et0_by_their_mark(session, farm):
    service = WeatherService(session, fake_fetch(hours_around(NOW, rain_mm=0.4, et0_mm=None)))
    service.refresh(farm, NOW)
    top = NOW.replace(minute=0)
    observed = service.observed_hours(farm.id, top - HOUR, top + 5 * HOUR)
    assert [(o.hour, o.precipitation_mm, o.et0_mm) for o in observed] == [
        (top - HOUR, 0.4, None),
        (top, 0.4, None),
    ]


def test_forecast_at_uses_the_last_one_issued_until_then(session, farm):
    early = NOW - 2 * HOUR
    WeatherService(session, fake_fetch(hours_around(early, rain_mm=1.0))).refresh(farm, early)
    later = [h.model_copy(update={"precipitation_mm": 9.0}) for h in hours_around(NOW)]
    service = WeatherService(session, fake_fetch(later))
    service.refresh(farm, NOW)
    top = NOW.replace(minute=0)
    before = service.forecast_at(farm.id, top, top, 24)
    assert (before.issued_at, before.hours) == (early, 24)
    assert (before.precipitation_mm, before.precipitation_probability_pct) == (24.0, 40.0)
    assert service.forecast_at(farm.id, NOW, top + HOUR, 24).precipitation_mm == 9.0 * 24
    assert service.forecast_at(farm.id, early - HOUR, top, 24) is None


def test_coming_forecast_is_the_one_irrigation_decides_with_hour_by_hour(session, farm):
    early = NOW - 2 * HOUR
    WeatherService(session, fake_fetch(hours_around(early, rain_mm=1.0))).refresh(farm, early)
    later = [h.model_copy(update={"precipitation_mm": 9.0}) for h in hours_around(NOW)]
    service = WeatherService(session, fake_fetch(later))
    service.refresh(farm, NOW)
    top = NOW.replace(minute=0)
    coming = service.coming_forecast(farm.id, NOW)
    # El de las 14:30 todavía no cuenta: el riego decide con el emitido hasta las 14:00.
    assert coming.window == service.forecast_at(farm.id, top, top, FORECAST_HOURS)
    assert coming.current is True
    assert [h.hour for h in coming.hours] == [top + step * HOUR for step in range(24)]
    assert {(h.precipitation_mm, h.precipitation_probability_pct) for h in coming.hours} == {
        (1.0, 40.0)
    }
    assert sum(h.precipitation_mm for h in coming.hours) == coming.window.precipitation_mm


def test_an_old_coming_forecast_is_shown_but_no_longer_current(session, farm):
    issued = NOW - FORECAST_MAX_AGE - 2 * HOUR
    WeatherService(session, fake_fetch(hours_around(issued))).refresh(farm, issued)
    coming = WeatherService(session).coming_forecast(farm.id, NOW)
    assert coming.current is False
    assert coming.window.issued_at == issued


def test_a_farm_without_forecast_has_no_coming_forecast(session, farm):
    assert WeatherService(session).coming_forecast(farm.id, NOW) is None


def test_old_forecasts_are_purged_and_observations_are_kept(session, farm):
    # P-30: el pronóstico emitido hace más de 90 días se borra; el reciente y lo observado no.
    old = NOW - timedelta(days=91)
    WeatherService(session, fake_fetch(hours_around(old))).refresh(farm, old)
    WeatherService(session, fake_fetch(hours_around(NOW))).refresh(farm, NOW)
    observed_before = len(records(session, "observation"))
    removed = WeatherService(session).purge_old_forecasts(NOW, retention_days=90)
    assert removed == STORED_FORECAST // HOUR
    issued = {r.forecast_issued_at.replace(tzinfo=UTC) for r in records(session, "forecast")}
    assert issued == {NOW}
    assert len(records(session, "observation")) == observed_before


def test_zero_retention_keeps_every_forecast(session, farm):
    old = NOW - timedelta(days=400)
    WeatherService(session, fake_fetch(hours_around(old))).refresh(farm, old)
    assert WeatherService(session).purge_old_forecasts(NOW, retention_days=0) == 0
    assert len(records(session, "forecast")) == STORED_FORECAST // HOUR


def test_forecasts_by_hour_match_forecast_at_hour_by_hour(session, farm):
    # RF-22 arma el pronóstico de cada hora de un periodo con dos consultas; tiene que dar lo
    # mismo que pedirlo hora por hora, incluida la hora sin ningún pronóstico emitido.
    early = NOW - 2 * HOUR
    WeatherService(session, fake_fetch(hours_around(early, rain_mm=1.0))).refresh(farm, early)
    later = [h.model_copy(update={"precipitation_mm": 9.0}) for h in hours_around(NOW)]
    service = WeatherService(session, fake_fetch(later))
    service.refresh(farm, NOW)
    first = early.replace(minute=0) - HOUR
    last = NOW.replace(minute=0) + 3 * HOUR
    windows = service.forecasts_by_hour(farm.id, first, last, 24)
    assert len(windows) == 7
    assert windows[first] is None
    for hour, window in windows.items():
        assert window == service.forecast_at(farm.id, hour, hour, 24)
