import math

import joblib
import pandas as pd
from fastapi.testclient import TestClient

from avonitor_inference.main import create_app

PREDICT = "/v1/irrigation/predict"
NUMERIC = (
    "soil_moisture_pct",
    "air_temperature_c",
    "air_humidity_pct",
    "light_detected",
    "rain_mm",
    "et0_mm",
    "forecast_24h_mm",
    "precipitation_probability_pct",
)


def test_predicts_the_last_hour_with_every_feature(client, make_payload, model_dir, feature_names):
    response = client.post(PREDICT, json=make_payload(48))
    assert response.status_code == 200
    body = response.json()
    assert list(body) == [
        "model_version",
        "irrigation_recommended",
        "probability",
        "threshold",
        "features",
    ]
    assert body["model_version"] == "irrigation-prueba"
    assert body["threshold"] == 0.4
    assert list(body["features"]) == feature_names
    assert body["features"]["soil_moisture_pct"] == 35.0
    # Con 48 h no hay 15 días de lecturas: la autocalibración de 30 días queda vacía (null).
    assert body["features"]["soil_moisture_p95_30d_pct"] is None
    assert body["irrigation_recommended"] == (body["probability"] >= body["threshold"])

    estimator = joblib.load(model_dir / "model.joblib")
    values = [math.nan if value is None else value for value in body["features"].values()]
    row = pd.DataFrame([values], columns=feature_names, dtype=float)
    assert body["probability"] == float(estimator.predict_proba(row)[0, 1])


def test_without_model_answers_503_with_the_reason(make_payload):
    response = TestClient(create_app(None)).post(PREDICT, json=make_payload(3))
    assert response.status_code == 503
    assert response.json() == {
        "detail": "Modelo de riego no disponible: IRRIGATION_MODEL_DIR no está configurada."
    }


def test_missing_hours_are_filled_like_rows_without_data(client, make_payload):
    complete = make_payload(30)
    missing = range(20, 23)
    with_gap = {
        **complete,
        "hours": [h for i, h in enumerate(complete["hours"]) if i not in missing],
    }
    empty = {**dict.fromkeys(NUMERIC), "weather_missing": True, "irrigated": False}
    explicit = {
        **complete,
        "hours": [{**h, **empty} if i in missing else h for i, h in enumerate(complete["hours"])],
    }
    gap_features = client.post(PREDICT, json=with_gap).json()["features"]
    assert gap_features == client.post(PREDICT, json=explicit).json()["features"]
    full = client.post(PREDICT, json=complete).json()["features"]
    assert gap_features["missing_readings_24h"] == full["missing_readings_24h"] + len(missing)


def test_light_counts_from_half_of_the_readings(client, make_payload):
    def light_hours(share):
        payload = make_payload(24)
        for row in payload["hours"]:
            row["light_detected"] = share
        return client.post(PREDICT, json=payload).json()["features"]["light_hours_24h"]

    assert light_hours(0.5) == 24
    assert light_hours(0.49) == 0
    assert light_hours(None) is None


def test_unknown_or_missing_variety_uses_unknown_variety(client, make_payload, feature_config):
    def traits(variety):
        features = client.post(PREDICT, json=make_payload(3, variety=variety)).json()["features"]
        return {race: features[f"race_{race}_share"] for race in ("antillana", "guatemalteca")}

    unknown = feature_config["unknown_variety"]
    expected = {race: unknown.get(race, 0.0) for race in ("antillana", "guatemalteca")}
    assert traits(None) == traits("Una Variedad Nueva") == expected
    assert traits("Hass")["guatemalteca"] == feature_config["varieties"]["hass"]["guatemalteca"]


def test_hours_with_an_offset_are_the_same_utc_hours(client, make_payload):
    payload = make_payload(5)
    local = [pd.Timestamp(row["hour"]).tz_convert("America/Bogota") for row in payload["hours"]]
    shifted = {
        **payload,
        "hours": [
            {**row, "hour": hour.isoformat()}
            for row, hour in zip(payload["hours"], local, strict=True)
        ],
    }
    assert shifted["hours"][-1]["hour"].endswith("-05:00")
    assert client.post(PREDICT, json=shifted).json() == client.post(PREDICT, json=payload).json()


def test_a_single_hour_is_enough_to_answer(client, make_payload):
    response = client.post(PREDICT, json=make_payload(1, variety=None))
    assert response.status_code == 200
    assert response.json()["features"]["soil_moisture_change_6h_pct"] is None
