import json
from datetime import UTC, datetime

import httpx
import pytest

from avonitor_core.integrations.weather import (
    MAX_DETAIL_CHARS,
    MAX_PAST_DAYS,
    WeatherProviderError,
    fetch_hourly,
)

# 2026-11-19 13:00 y 14:00 UTC, como las entrega Open-Meteo con `timeformat=unixtime`.
HOURS = [1795093200, 1795096800]


def forecast(**overrides) -> dict:
    hourly = {
        "time": HOURS,
        "precipitation": [0.4, 0.0],
        "precipitation_probability": [65, None],
        "temperature_2m": [24.1, 25.0],
        "relative_humidity_2m": [80, 78],
        "wind_speed_10m": [1.2, 0.8],
        "et0_fao_evapotranspiration": [0.39, None],
    }
    return {"latitude": 7.1, "longitude": -73.1, "hourly": {**hourly, **overrides}}


def client_answering(status: int, body: object, seen: list | None = None) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(request)
        content = body if isinstance(body, bytes) else json.dumps(body).encode()
        return httpx.Response(status, content=content)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_hours_come_in_utc_with_the_requested_units():
    seen: list[httpx.Request] = []
    hours = fetch_hourly(7.1193, -73.1227, client_answering(200, forecast(), seen))
    assert [hour.ends_at for hour in hours] == [
        datetime(2026, 11, 19, 13, tzinfo=UTC),
        datetime(2026, 11, 19, 14, tzinfo=UTC),
    ]
    first = hours[0]
    assert (first.precipitation_mm, first.precipitation_probability_pct) == (0.4, 65)
    assert (first.temperature_c, first.air_humidity_pct, first.wind_speed_ms) == (24.1, 80, 1.2)
    assert (first.et0_mm, hours[1].et0_mm) == (0.39, None)
    assert hours[1].precipitation_probability_pct is None
    params = seen[0].url.params
    assert "et0_fao_evapotranspiration" in params["hourly"].split(",")
    assert (params["timezone"], params["timeformat"], params["wind_speed_unit"]) == (
        "GMT",
        "unixtime",
        "ms",
    )
    assert (params["latitude"], params["past_days"]) == ("7.1193", "3")


def test_past_days_can_cover_a_longer_gap_within_the_provider_limit():
    seen: list[httpx.Request] = []
    fetch_hourly(7.1, -73.1, client_answering(200, forecast(), seen), past_days=30)
    assert seen[0].url.params["past_days"] == "30"
    with pytest.raises(ValueError, match="past_days"):
        fetch_hourly(7.1, -73.1, client_answering(200, forecast()), past_days=MAX_PAST_DAYS + 1)


def test_provider_error_keeps_its_reason_short():
    body = {"error": True, "reason": "Latitude must be in range of -90 to 90. " * 20}
    with pytest.raises(WeatherProviderError, match="respondió 400: .*Latitude") as error:
        fetch_hourly(99.0, 0.0, client_answering(400, body))
    assert len(str(error.value)) <= MAX_DETAIL_CHARS


def test_no_answer_is_a_provider_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("sin red", request=request)

    with pytest.raises(WeatherProviderError, match="Sin respuesta"):
        fetch_hourly(7.1, -73.1, httpx.Client(transport=httpx.MockTransport(handler)))


@pytest.mark.parametrize(
    "body",
    [
        b"<html>mantenimiento</html>",
        forecast(precipitation=[0.4]),
        forecast(precipitation_probability=[120, 0]),
        forecast(precipitation=[-1.0, 0.0]),
        forecast(et0_fao_evapotranspiration=[-0.1, 0.0]),
        {"hourly": {"time": HOURS}},
        forecast(time=[10**20, HOURS[1]]),
        forecast(time=[10**12, HOURS[1]]),
    ],
    ids=[
        "no-es-json",
        "largos-distintos",
        "probabilidad-fuera",
        "lluvia-negativa",
        "et0-negativa",
        "sin-series",
        "hora-desbordada",
        "hora-fuera-de-rango",
    ],
)
def test_unexpected_answer_is_a_provider_error(body):
    with pytest.raises(WeatherProviderError, match="inesperada"):
        fetch_hourly(7.1, -73.1, client_answering(200, body))
