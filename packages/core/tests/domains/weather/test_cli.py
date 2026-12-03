from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from avonitor_core.domains.farms.schemas import FarmCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.weather import cli
from avonitor_core.integrations import weather as provider
from avonitor_core.integrations.weather import WeatherHour, WeatherProviderError


@pytest.fixture
def farm_session(session, monkeypatch):
    FarmService(session).create_farm(
        FarmCreate(
            mqtt_farm_id="finca-uts",
            name="Finca UTS",
            municipality="Bucaramanga, Santander",
            latitude=Decimal("7.1193"),
            longitude=Decimal("-73.1227"),
        )
    )
    monkeypatch.setattr(cli, "SessionLocal", lambda: nullcontext(session))
    monkeypatch.setattr(cli, "engine", session.get_bind())
    return session


def test_the_command_refreshes_the_farms_and_exits_ok(farm_session, monkeypatch):
    def fetch(latitude: float, longitude: float, *, past_days: int = 3) -> list[WeatherHour]:
        start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
        return [WeatherHour(ends_at=start - timedelta(hours=1), precipitation_mm=0.2)]

    monkeypatch.setattr(provider, "fetch_hourly", fetch)
    assert cli.main([]) == 0


def test_the_command_exits_with_an_error_when_a_farm_fails(farm_session, monkeypatch):
    def failing(latitude: float, longitude: float, *, past_days: int = 3) -> list[WeatherHour]:
        raise WeatherProviderError("Sin respuesta de open-meteo")

    monkeypatch.setattr(provider, "fetch_hourly", failing)
    assert cli.main([]) == 1


def test_a_second_copy_in_the_same_hour_does_not_ask_again(farm_session, monkeypatch):
    calls = []

    def fetch(latitude: float, longitude: float, *, past_days: int = 3) -> list[WeatherHour]:
        calls.append(latitude)
        start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
        return [WeatherHour(ends_at=start - timedelta(hours=1), precipitation_mm=0.2)]

    monkeypatch.setattr(provider, "fetch_hourly", fetch)
    assert cli.main([]) == 0
    assert cli.main([]) == 0
    assert len(calls) == 1


def test_the_command_purges_forecasts_with_the_configured_retention(farm_session, monkeypatch):
    asked = []

    def fetch(latitude: float, longitude: float, *, past_days: int = 3) -> list[WeatherHour]:
        start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
        return [WeatherHour(ends_at=start - timedelta(hours=1), precipitation_mm=0.2)]

    def purge(self, now: datetime, retention_days: int) -> int:
        asked.append(retention_days)
        return 0

    monkeypatch.setattr(provider, "fetch_hourly", fetch)
    monkeypatch.setattr(cli.settings, "weather_forecast_retention_days", 30)
    monkeypatch.setattr(cli.WeatherService, "purge_old_forecasts", purge)
    assert cli.main([]) == 0
    assert asked == [30]
