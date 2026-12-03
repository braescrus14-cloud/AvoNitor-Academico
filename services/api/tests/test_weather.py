from datetime import UTC, datetime, timedelta

import pytest

from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.weather.service import WeatherService
from avonitor_core.integrations import weather as provider
from avonitor_core.integrations.weather import WeatherHour, WeatherProviderError

TODAY = "/api/v1/weather/today"
HOURS = "/api/v1/weather/hours"
FORECAST = "/api/v1/weather/forecast"
HOUR = timedelta(hours=1)


@pytest.fixture
def open_meteo(monkeypatch) -> list:
    """Reemplaza a Open-Meteo: 1 mm en cada una de las últimas 2 h y 30 % en las próximas."""
    calls: list = []

    def fetch(latitude: float, longitude: float, *, past_days: int = 3) -> list[WeatherHour]:
        calls.append((latitude, longitude))
        start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
        past = [WeatherHour(ends_at=start - step * HOUR, precipitation_mm=1.0) for step in (0, 1)]
        coming = [
            WeatherHour(ends_at=start + step * HOUR, precipitation_probability_pct=30)
            for step in (1, 2)
        ]
        return past + coming

    monkeypatch.setattr(provider, "fetch_hourly", fetch)
    return calls


def test_weather_needs_a_session(client, world, open_meteo):
    assert client.get(TODAY).status_code == 401


def test_farmer_gets_the_weather_of_its_only_farm(client, world, login, open_meteo):
    response = client.get(TODAY, headers=login("luis@finca.co"))
    assert response.status_code == 200
    body = response.json()
    assert (body["farm_id"], body["source"]) == ("finca-uts", "open-meteo")
    assert (body["precipitation_mm"], body["precipitation_probability_pct"]) == (2.0, 30.0)
    assert open_meteo == [(7.0811, -73.0498)]


def test_farmer_gets_404_for_a_farm_it_does_not_see(client, world, login, open_meteo):
    response = client.get(TODAY, params={"farm_id": "finca-dos"}, headers=login("luis@finca.co"))
    assert response.status_code == 404
    assert open_meteo == []


def test_admin_with_several_farms_must_say_which(client, world, login, open_meteo):
    headers = login("ana@finca.co")
    assert client.get(TODAY, headers=headers).status_code == 400
    response = client.get(TODAY, params={"farm_id": "finca-dos"}, headers=headers)
    assert response.json()["farm_id"] == "finca-dos"


def hours_params(**extra) -> dict:
    now = datetime.now(UTC)
    return {"from": (now - 3 * HOUR).isoformat(), "to": now.isoformat(), **extra}


def test_farmer_gets_the_hourly_rain_of_its_farm(client, world, login, open_meteo):
    headers = login("luis@finca.co")
    # `today` guarda las horas del proveedor; `hours` solo lee lo guardado.
    assert client.get(TODAY, headers=headers).status_code == 200
    response = client.get(HOURS, params=hours_params(), headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["farm_id"] == "finca-uts"
    assert [item["precipitation_mm"] for item in body["hours"]] == [1.0, 1.0]
    assert len(open_meteo) == 1


def test_hourly_rain_hides_a_farm_the_user_does_not_see(client, world, login, open_meteo):
    params = hours_params(farm_id="finca-dos")
    assert client.get(HOURS, params=params, headers=login("luis@finca.co")).status_code == 404
    assert client.get(HOURS, params=params, headers=login("ana@finca.co")).status_code == 200


def test_hourly_rain_rejects_more_than_eight_days(client, world, login, open_meteo):
    now = datetime.now(UTC)
    params = {"from": (now - timedelta(days=9)).isoformat(), "to": now.isoformat()}
    response = client.get(HOURS, params=params, headers=login("luis@finca.co"))
    assert response.status_code == 400


def test_forecast_is_empty_until_the_farm_has_weather(client, world, login, open_meteo):
    response = client.get(FORECAST, headers=login("luis@finca.co"))
    assert response.status_code == 200
    assert response.json() == {"farm_id": "finca-uts", "forecast": None}
    assert open_meteo == []


def test_farmer_gets_the_coming_forecast_of_its_farm(client, db, world, login, open_meteo):
    headers = login("luis@finca.co")
    # El riego decide con el pronóstico emitido hasta la hora en punto: se guarda uno de
    # hace una hora, como si la consulta anterior hubiera sido entonces.
    earlier = datetime.now(UTC) - HOUR
    with db() as session:
        WeatherService(session).refresh(FarmService(session).get_farm("finca-uts"), earlier)
    response = client.get(FORECAST, headers=headers)
    assert response.status_code == 200
    forecast = response.json()["forecast"]
    assert forecast["current"] is True
    # Desde la hora en punto: la de ahora (sin probabilidad en el falso) y las dos siguientes.
    probabilities = [hour["precipitation_probability_pct"] for hour in forecast["hours"]]
    assert probabilities == [None, 30.0, 30.0]
    assert forecast["window"]["precipitation_probability_pct"] == 30.0


def test_forecast_hides_a_farm_the_user_does_not_see(client, world, login, open_meteo):
    params = {"farm_id": "finca-dos"}
    assert client.get(FORECAST, params=params, headers=login("luis@finca.co")).status_code == 404
    assert client.get(FORECAST, headers=login("ana@finca.co")).status_code == 400


def test_weather_is_unavailable_without_provider_or_stored_data(client, world, login, monkeypatch):
    def failing(latitude: float, longitude: float, *, past_days: int = 3) -> list[WeatherHour]:
        raise WeatherProviderError("Sin respuesta de open-meteo")

    monkeypatch.setattr(provider, "fetch_hourly", failing)
    response = client.get(TODAY, headers=login("luis@finca.co"))
    assert response.status_code == 503


SERVICE = "/api/v1/system/weather-service"


@pytest.mark.parametrize(("method", "path"), [("get", SERVICE), ("post", f"{SERVICE}/check")])
def test_weather_service_is_only_for_an_admin(client, world, login, open_meteo, method, path):
    assert client.request(method, path).status_code == 401
    assert client.request(method, path, headers=login("luis@finca.co")).status_code == 403


def test_admin_checks_the_provider_and_sees_its_health(client, world, login, open_meteo):
    headers = login("ana@finca.co")
    checked = client.post(f"{SERVICE}/check", headers=headers)
    assert checked.status_code == 200
    body = checked.json()
    assert (body["provider"], body["status"], body["success_rate_24h_pct"]) == (
        "open-meteo",
        "ok",
        100.0,
    )
    assert body["checks"][0]["latency_ms"] >= 0
    assert client.get(SERVICE, headers=headers).json()["checks"] == body["checks"]


def test_failed_check_answers_502_and_stays_in_the_log(client, world, login, monkeypatch):
    def failing(latitude: float, longitude: float, *, past_days: int = 3) -> list[WeatherHour]:
        raise WeatherProviderError("Sin respuesta de open-meteo")

    monkeypatch.setattr(provider, "fetch_hourly", failing)
    headers = login("ana@finca.co")
    response = client.post(f"{SERVICE}/check", headers=headers)
    assert response.status_code == 502
    assert response.json() == {"detail": "Sin respuesta de open-meteo"}
    status = client.get(SERVICE, headers=headers).json()
    assert (status["status"], status["checks"][0]["detail"]) == (
        "error",
        "Sin respuesta de open-meteo",
    )
