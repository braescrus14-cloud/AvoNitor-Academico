import json

import httpx
import pytest

from avonitor_core.config import settings
from avonitor_core.integrations.inference import (
    PREDICT_PATH,
    QUALITY_PATH,
    InferenceError,
    ModelUnavailableError,
    check_reading_quality,
    predict_irrigation,
)

PAYLOAD = {"variety": "hass", "hours": [{"hour": "2026-11-19T13:00:00Z", "irrigated": False}]}
ANSWER = {
    "model_version": "irrigation-0.2.0",
    "irrigation_recommended": True,
    "probability": 0.83,
    "threshold": 0.21,
    "features": {"soil_moisture_pct": 31.2, "et0_24h_mm": None},
}


def client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def answering(status: int, body: object) -> httpx.Client:
    content = body if isinstance(body, bytes) else json.dumps(body).encode()
    return client(lambda request: httpx.Response(status, content=content))


def test_the_series_is_posted_and_the_prediction_parsed():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=ANSWER)

    prediction = predict_irrigation(PAYLOAD, client(handler))
    assert str(seen[0].url) == f"{settings.inference_url}{PREDICT_PATH}"
    assert json.loads(seen[0].content) == PAYLOAD
    assert (prediction.model_version, prediction.probability) == ("irrigation-0.2.0", 0.83)
    assert prediction.features["et0_24h_mm"] is None


def test_without_a_loaded_model_the_error_says_so():
    with pytest.raises(ModelUnavailableError, match="no tiene un modelo"):
        predict_irrigation(PAYLOAD, answering(503, {"detail": "Modelo no cargado"}))


@pytest.mark.parametrize(
    ("status", "body", "message"),
    [
        (500, b"boom", "respondi"),
        (422, {"detail": "hours"}, "422"),
        (200, {**ANSWER, "probability": 1.4}, "inesperada"),
        (200, b"<html>", "inesperada"),
    ],
)
def test_errors_and_unexpected_answers_are_typed(status, body, message):
    with pytest.raises(InferenceError, match=message):
        predict_irrigation(PAYLOAD, answering(status, body))


@pytest.mark.parametrize(
    ("error", "message"),
    [(httpx.ReadTimeout("lento"), "a tiempo"), (httpx.ConnectError("caída"), "consultar")],
)
def test_a_dead_or_slow_inference_is_one_failed_attempt(error, message):
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise error

    with pytest.raises(InferenceError, match=message):
        predict_irrigation(PAYLOAD, client(handler))
    assert len(calls) == 1


def test_the_quality_check_is_posted_and_its_findings_parsed():
    seen = []
    answer = {
        "model_version": "quality-0.1.0",
        "hour": "2026-11-19T13:00:00Z",
        "findings": [{"check": "soil_stuck", "severity": "warning", "evidence": {"hours": 8}}],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=answer)

    result = check_reading_quality({"hours": PAYLOAD["hours"]}, client(handler))
    assert str(seen[0].url) == settings.inference_url.rstrip("/") + QUALITY_PATH
    assert result.model_version == "quality-0.1.0"
    assert [(f.check, f.evidence) for f in result.findings] == [("soil_stuck", {"hours": 8.0})]


@pytest.mark.parametrize(
    ("status", "body"), [(500, b"falla"), (200, {"model_version": "quality-0.1.0"})]
)
def test_a_broken_quality_answer_is_an_inference_error(status, body):
    with pytest.raises(InferenceError):
        check_reading_quality({"hours": []}, answering(status, body))
