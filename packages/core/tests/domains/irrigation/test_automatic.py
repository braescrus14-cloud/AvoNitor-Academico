"""Cuándo una recomendación se vuelve riego automático (CU-08, RF-16, RF-20)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from avonitor_core.domains.irrigation.automatic import (
    AUTOMATIC_DURATION_S,
    MAX_READING_AGE,
    automatic_duration,
)
from avonitor_core.domains.irrigation.schemas import (
    NodeSettingsRead,
    QualityFindingRead,
    ReadingQualityRead,
    RecommendationRead,
)

NOW = datetime(2026, 11, 21, 14, 0, tzinfo=UTC)
NODE = uuid.uuid4()


def settings(**changes) -> NodeSettingsRead:
    values = {
        "node_id": NODE,
        "automatic_mode": True,
        "max_duration_s": 3600,
        "soil_moisture_trigger_pct": 45.0,
        "read_interval_s": 60,
        "nominal_flow_lpm": None,
        "updated_by": None,
        "updated_at": None,
    }
    return NodeSettingsRead(**{**values, **changes})


def recommendation(soil_pct: float | None = 30.0, **changes) -> RecommendationRead:
    values = {
        "id": uuid.uuid4(),
        "node_id": NODE,
        "model_id": uuid.uuid4(),
        "model_version": "irrigation-0.2.0",
        "irrigation_recommended": True,
        "probability": 0.8,
        "inputs": {"soil_moisture_pct": soil_pct},
        "trigger": "automatic",
        "reason": "El modelo recomienda regar.",
        "created_at": NOW,
    }
    return RecommendationRead(**{**values, **changes})


def test_a_dry_node_in_automatic_mode_irrigates_the_default_time():
    duration_s, why = automatic_duration(recommendation(), settings(), NOW, NOW)
    assert duration_s == AUTOMATIC_DURATION_S
    assert "30.0 %" in why


def test_the_duration_never_passes_the_node_maximum():
    duration_s, _ = automatic_duration(recommendation(), settings(max_duration_s=120), NOW, NOW)
    assert duration_s == 120


@pytest.mark.parametrize(
    ("done", "node_settings", "last_reading_at", "reason"),
    [
        (recommendation(), settings(automatic_mode=False), NOW, "modo automático"),
        (recommendation(irrigation_recommended=False), settings(), NOW, "no recomienda"),
        # Sin modelo (inferencia caída) no se riega solo (tarjeta 14).
        (recommendation(model_id=None), settings(), NOW, "no recomienda"),
        (recommendation(), settings(), NOW - MAX_READING_AGE - timedelta(seconds=1), "10 min"),
        (recommendation(), settings(), None, "10 min"),
        (recommendation(soil_pct=None), settings(), NOW, "humedad"),
        # El disparo del nodo (RF-20) manda aunque el modelo recomiende regar.
        (recommendation(soil_pct=40.0), settings(soil_moisture_trigger_pct=35.0), NOW, "disparo"),
        (recommendation(soil_pct=45.0), settings(), NOW, "disparo"),
    ],
    ids=[
        "modo-apagado",
        "no-recomienda",
        "sin-modelo",
        "datos-viejos",
        "sin-datos",
        "sin-humedad",
        "disparo-bajo",
        "en-el-disparo",
    ],
)
def test_it_does_not_irrigate_and_says_why(done, node_settings, last_reading_at, reason):
    duration_s, why = automatic_duration(done, node_settings, last_reading_at, NOW)
    assert duration_s is None
    assert reason in why


def quality(*checks: str) -> ReadingQualityRead:
    return ReadingQualityRead(
        model_version="quality-0.1.0",
        findings=[
            QualityFindingRead(check=check, severity="warning", evidence={"hours": 8.0})
            for check in checks
        ],
    )


@pytest.mark.parametrize("check", ["soil_stuck", "soil_disconnected", "soil_saturated"])
def test_a_faulty_soil_probe_stops_automatic_irrigation(check):
    # Con la sonda pegada en un valor seco el automático regaría una y otra vez (ADR 0013).
    done = recommendation(quality=quality("light_never", check))
    duration_s, why = automatic_duration(done, settings(), NOW, NOW)
    assert duration_s is None
    assert check in why and "sonda del suelo" in why


@pytest.mark.parametrize("found", [(), ("soil_jump",), ("light_never", "air_sensor_missing")])
def test_findings_that_are_not_a_faulty_probe_do_not_stop_it(found):
    done = recommendation(quality=quality(*found))
    duration_s, _ = automatic_duration(done, settings(), NOW, NOW)
    assert duration_s == AUTOMATIC_DURATION_S


def test_without_a_quality_check_it_irrigates_as_before():
    duration_s, _ = automatic_duration(recommendation(quality=None), settings(), NOW, NOW)
    assert duration_s == AUTOMATIC_DURATION_S
