from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from avonitor_inference.main import create_app

URL = "/v1/reading-quality/check"
START = datetime(2026, 11, 20, 5, tzinfo=UTC)  # medianoche en Colombia


def hour_row(index: int, **values) -> dict:
    local = (START.hour + index - 5) % 24
    return {
        "hour": (START + timedelta(hours=index)).isoformat(),
        "soil_moisture_pct": round(50 - 0.1 * index + (index % 3) * 0.3, 1),
        "air_temperature_c": 21.0,
        "air_humidity_pct": 70.0,
        "light_detected": 1.0 if 7 <= local <= 17 else 0.0,
        "rain_mm": 0.0,
        "et0_mm": 0.1,
        "forecast_24h_mm": 0.0,
        "precipitation_probability_pct": 10.0,
        "weather_missing": False,
        "irrigated": False,
    } | values


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(None))


def test_a_healthy_series_answers_without_findings_and_without_a_model(client):
    response = client.post(URL, json={"hours": [hour_row(i) for i in range(72)]})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["model_version"] == "quality-0.1.1"
    assert body["hour"].startswith((START + timedelta(hours=71)).isoformat()[:13])
    assert body["findings"] == []


def test_a_stuck_probe_comes_with_how_long_and_the_frozen_value(client):
    rows = [hour_row(i) for i in range(64)] + [
        hour_row(i, soil_moisture_pct=43.2) for i in range(64, 72)
    ]
    findings = client.post(URL, json={"hours": rows}).json()["findings"]
    assert findings == [
        {
            "check": "soil_stuck",
            "severity": "warning",
            "evidence": {"hours": 8.0, "soil_moisture_pct": 43.2},
        }
    ]


def test_missing_hours_count_as_not_arrived_and_do_not_hide_a_finding(client):
    # El core manda la rejilla completa, pero si faltara una hora no debe correr la serie.
    rows = [hour_row(i) for i in range(60)] + [
        hour_row(i, soil_moisture_pct=0.0) for i in range(62, 72)
    ]
    findings = client.post(URL, json={"hours": rows}).json()["findings"]
    assert [item["check"] for item in findings] == ["soil_disconnected"]
    rows = [hour_row(i) for i in range(70)] + [
        hour_row(i, soil_moisture_pct=0.0) for i in range(70, 72)
    ]
    findings = client.post(URL, json={"hours": rows}).json()["findings"]
    assert [item["check"] for item in findings] == ["soil_disconnected"]


def test_hours_out_of_order_are_rejected(client):
    rows = [hour_row(1), hour_row(0)]
    response = client.post(URL, json={"hours": rows})
    assert response.status_code == 422


def test_a_probe_connected_mid_hour_is_not_a_jump(client):
    """El 25-11 la sonda suelta se conectó a mitad de hora en suelo regado: la hora promedió
    71,4 % (entre 0 % y 100 %) y la siguiente 100 %. No es un salto."""
    rows = [hour_row(i) for i in range(66)] + [
        hour_row(66, soil_moisture_pct=0.0),
        hour_row(67, soil_moisture_pct=0.0),
        hour_row(
            68, soil_moisture_pct=71.4, soil_moisture_min_pct=0.0, soil_moisture_max_pct=100.0
        ),
        hour_row(69, soil_moisture_pct=100.0),
    ]
    findings = client.post(URL, json={"hours": rows}).json()["findings"]
    assert "soil_jump" not in [item["check"] for item in findings]
