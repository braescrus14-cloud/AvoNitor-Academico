import pytest

from avonitor_inference.schemas import MAX_HOURS

PREDICT = "/v1/irrigation/predict"
SECRET_VALUE = 123.456  # no debe volver en la respuesta de error


def last_row(payload: dict, **values) -> dict:
    """La petición con la última hora cambiada."""
    return {**payload, "hours": [*payload["hours"][:-1], {**payload["hours"][-1], **values}]}


@pytest.mark.parametrize(
    "values",
    [
        {"soil_moisture_pct": SECRET_VALUE},
        {"air_humidity_pct": -SECRET_VALUE},
        {"light_detected": 1.5},
        {"rain_mm": -SECRET_VALUE},
        {"et0_mm": -0.1},
        {"forecast_24h_mm": -1.0},
        {"precipitation_probability_pct": SECRET_VALUE},
        {"hour": "2026-11-19T13:30:00Z"},
        {"hour": "2026-11-19T13:00:00"},  # sin zona: no se sabe qué hora es
        {"hour": "2026-11-19T13:00:00+05:30"},  # 07:30 UTC, no es una hora en punto UTC
        {"illuminance_lux": SECRET_VALUE},
        {"weather_missing": None},
    ],
)
def test_rejects_invalid_hours_without_echoing_them(client, make_payload, values):
    response = client.post(PREDICT, json=last_row(make_payload(3), **values))
    assert response.status_code == 422
    errors = response.json()["detail"]
    assert errors and all(set(error) == {"loc", "msg", "type"} for error in errors)
    assert str(SECRET_VALUE) not in response.text


def test_requires_every_column(client, make_payload):
    payload = make_payload(2)
    del payload["hours"][0]["et0_mm"]
    assert client.post(PREDICT, json=payload).status_code == 422


@pytest.mark.parametrize("count", [0, MAX_HOURS + 1])
def test_rejects_an_empty_or_too_long_series(client, make_payload, count):
    payload = make_payload(max(count, 1))
    payload["hours"] = payload["hours"][:count]
    assert client.post(PREDICT, json=payload).status_code == 422


def test_accepts_the_longest_series(client, make_payload):
    assert client.post(PREDICT, json=make_payload(MAX_HOURS)).status_code == 200


def test_rejects_unordered_or_repeated_hours(client, make_payload):
    payload = make_payload(3)
    reversed_hours = {**payload, "hours": payload["hours"][::-1]}
    repeated = {**payload, "hours": [*payload["hours"], payload["hours"][-1]]}
    assert client.post(PREDICT, json=reversed_hours).status_code == 422
    assert client.post(PREDICT, json=repeated).status_code == 422


def test_rejects_a_series_that_spans_too_many_hours(client, make_payload):
    long = make_payload(MAX_HOURS + 1)
    sparse = {**long, "hours": [long["hours"][0], long["hours"][-1]]}
    assert client.post(PREDICT, json=sparse).status_code == 422


def test_rejects_a_body_that_is_not_json(client):
    response = client.post(
        PREDICT, content=b"{no es json", headers={"content-type": "application/json"}
    )
    assert response.status_code == 422
    assert "no es json" not in response.text
