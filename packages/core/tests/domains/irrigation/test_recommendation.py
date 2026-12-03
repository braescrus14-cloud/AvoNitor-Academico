import uuid
from datetime import UTC, datetime, timedelta

import pytest

from avonitor_core.domains.irrigation import inputs
from avonitor_core.domains.irrigation.recommendation import decide
from avonitor_core.domains.irrigation.schemas import AiModelRead
from avonitor_core.domains.telemetry.schemas import HourlyReading
from avonitor_core.domains.weather.schemas import ForecastWindow
from avonitor_core.integrations.inference import IrrigationPrediction

H = datetime(2026, 11, 19, 14, 0, tzinfo=UTC)
FEATURES = ["soil_moisture_pct", "air_temperature_c", "variety_cold_block_c"]
MODEL = AiModelRead(
    id=uuid.uuid4(),
    name="irrigation",
    version="irrigation-0.2.0",
    algorithm="gradient_boosting",
    trained_at=None,
    features=FEATURES,
    metrics=None,
    threshold=0.21,
    is_active=True,
)


def series(
    soil: float | None = 31.0,
    temperature: float | None = 18.0,
    probability: float | None = 20.0,
    readings: int = 3,
) -> inputs.NodeInputs:
    last = HourlyReading(
        hour=H,
        readings=readings,
        soil_moisture_pct=soil,
        air_temperature_c=temperature,
        air_humidity_pct=70.0,
        light_detected=1.0,
    )
    window = ForecastWindow(
        issued_at=H - timedelta(minutes=55),
        precipitation_mm=2.0,
        precipitation_probability_pct=probability,
        hours=24,
    )
    return inputs.NodeInputs(
        node_id=uuid.uuid4(),
        decision_hour=H,
        variety="hass",
        hours=inputs.build_hours(H, [last] if readings else [], [], window, []),
        readings_last_hour=readings,
        forecast_issued_at=window.issued_at,
    )


def prediction(
    probability: float = 0.8,
    cold_block: float | None = 2.0,
    model_version: str = MODEL.version,
    features: dict[str, float | None] | None = None,
) -> IrrigationPrediction:
    if features is None:
        features = {
            "soil_moisture_pct": 31.0,
            "air_temperature_c": 18.0,
            "variety_cold_block_c": cold_block,
        }
    return IrrigationPrediction(
        model_version=model_version,
        irrigation_recommended=probability >= MODEL.threshold,
        probability=probability,
        threshold=MODEL.threshold,
        features=features,
    )


def test_the_model_decides_when_no_rule_applies():
    yes = decide(series(), "automatic", MODEL, prediction(0.8))
    assert (yes.irrigation_recommended, yes.model_id, yes.probability) == (True, MODEL.id, 0.8)
    assert yes.reason == "El modelo recomienda regar (probabilidad 0,8, umbral 0,21)."
    assert set(yes.inputs) == set(FEATURES)
    no = decide(series(), "automatic", MODEL, prediction(0.1))
    assert not no.irrigation_recommended and no.reason.startswith("El modelo no recomienda")


@pytest.mark.parametrize(
    ("temperature", "cold_block", "blocked"),
    [(2.5, 2.0, True), (2.6, 2.0, False), (4.4, None, True), (4.6, None, False)],
)
def test_frost_blocks_by_variety_with_the_sensor_error(temperature, cold_block, blocked):
    """Hass bloquea en 2,0 °C más el error del DHT22; sin la feature, el de la antillana (4,0)."""
    result = decide(
        series(temperature=temperature), "automatic", MODEL, prediction(0.9, cold_block)
    )
    assert result.irrigation_recommended is not blocked
    assert ("riesgo de helada" in result.reason) is blocked
    assert result.model_id == MODEL.id


def test_rain_of_70_percent_or_more_blocks_irrigation():
    blocked = decide(series(probability=70), "automatic", MODEL, prediction(0.9))
    assert not blocked.irrigation_recommended
    assert blocked.reason == (
        "No se riega: probabilidad de lluvia de 70 % en las próximas 24 h (bloquea desde 70 %)."
        " El modelo recomendaba regar (probabilidad 0,9, umbral 0,21)."
    )
    assert decide(series(probability=69.9), "automatic", MODEL, prediction(0.9)).reason.startswith(
        "El modelo recomienda"
    )


@pytest.mark.parametrize(
    ("node", "message"),
    [
        ({"readings": 0}, "no envió lecturas en la última hora"),
        ({"soil": None}, "humedad del suelo"),
        ({"soil": 0.0}, "humedad del suelo"),
        ({"temperature": None}, "descartar una helada"),
    ],
)
def test_a_node_without_valid_data_is_not_irrigated(node, message):
    result = decide(series(**node), "automatic", MODEL, prediction(0.9))
    assert not result.irrigation_recommended and message in result.reason
    assert result.reason.startswith("No se riega:")


@pytest.mark.parametrize(
    ("model", "answer", "error", "message"),
    [
        (None, None, None, "no hay un modelo de riego vigente"),
        (MODEL, None, "la inferencia no respondió a tiempo", "no hubo inferencia (la inferencia"),
        (MODEL, prediction(model_version="irrigation-9.9.9"), None, "el vigente es irrigation-0.2"),
        (MODEL, prediction(features={"otra": 1.0}), None, "no devolvió las features"),
    ],
)
def test_without_the_active_model_nothing_is_irrigated(model, answer, error, message):
    result = decide(series(), "manual", model, answer, error)
    assert (result.model_id, result.probability, result.irrigation_recommended) == (
        None,
        None,
        False,
    )
    assert message in result.reason
    # Sin modelo se guarda lo que el core sabe de la última hora (las seis del FDC).
    if answer is None:
        assert result.inputs["soil_moisture_pct"] == 31.0
        assert result.inputs["precipitation_probability_pct"] == 20.0
