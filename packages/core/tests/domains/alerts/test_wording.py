"""Cómo se dicen las alertas: claras, sin términos técnicos y bien escritas."""

import re
import uuid
from datetime import UTC, datetime

import pytest

from avonitor_core.domains.alerts.anomalies import TEXTS, anomaly_alert
from avonitor_core.domains.alerts.rules import FAILED_IRRIGATION, METRICS
from avonitor_core.domains.alerts.wording import (
    THRESHOLD_TEXTS,
    duration_words,
    moment_text,
    pick,
    threshold_text,
)
from avonitor_core.domains.devices.schemas import NodeRead
from avonitor_core.domains.irrigation.schemas import QualityFindingRead

# 14:04 UTC son las 9:04 de la mañana en la finca; 00:30 UTC, las 7:30 de la noche anterior.
MORNING = datetime(2026, 11, 25, 14, 4, tzinfo=UTC)
EVENING = datetime(2026, 11, 26, 0, 30, tzinfo=UTC)
# Palabras que no entiende quien no programa y que una alerta no debe decir.
JARGON = ("quality", "modelo", "adc", "umbral", "relé", "telemetr", "mqtt", "dht", "ldr")
EVIDENCE = {"hours": 8.0, "soil_moisture_pct": 43.2, "from_pct": 40.0, "to_pct": 72.5}


def well_written(text: str) -> None:
    """Sin marcadores sin llenar, sin doble punto y sin jerga."""
    assert "{" not in text and "}" not in text
    assert ".." not in text and "  " not in text
    assert not [word for word in JARGON if word in text.lower()], text


@pytest.mark.parametrize(
    ("moment", "text"),
    [(MORNING, "el 25 de nov. a las 9:04 a. m."), (EVENING, "el 25 de nov. a las 7:30 p. m.")],
)
def test_the_moment_is_said_in_the_farm_time_like_the_web(moment, text):
    assert moment_text(moment) == text


@pytest.mark.parametrize(
    ("seconds", "text"),
    [
        (60, "1 minuto"),
        (300, "5 minutos"),
        (3600, "1 hora"),
        (5400, "1 hora y 30 minutos"),
        (90, "90 segundos"),
    ],
)
def test_durations_read_naturally(seconds, text):
    assert duration_words(seconds) == text


def test_a_variant_is_always_the_same_for_the_same_alert():
    options = ("uno", "dos", "tres")
    assert pick(options, "nodo", 1) == pick(options, "nodo", 1)
    assert {pick(options, "nodo", n) for n in range(30)} == set(options)


@pytest.mark.parametrize(("metric", "direction"), list(THRESHOLD_TEXTS))
def test_every_threshold_text_says_what_happened_and_what_to_do(metric, direction):
    _, unit = METRICS[metric]
    text = threshold_text(
        metric, direction == "low", "Nodo Norte", f"30,3 {unit}", f"30 {unit}", MORNING, "k"
    )
    well_written(text)
    assert "Nodo Norte" in text and f"30,3 {unit}" in text and f"30 {unit}" in text
    assert "el 25 de nov. a las 9:04 a. m." in text
    # Qué pasó y qué hacer: al menos dos oraciones.
    assert len(re.findall(r"[.;] [A-ZÁÉÍÓÚ]|; [a-z]", text)) >= 1


def test_every_metric_with_rules_has_both_texts():
    assert {metric for metric, _ in THRESHOLD_TEXTS} == set(METRICS)


@pytest.mark.parametrize("check", list(TEXTS))
def test_every_model_alert_reads_plainly(check):
    node = NodeRead.model_construct(id=uuid.uuid4(), farm_id=uuid.uuid4(), name="Nodo Norte")
    finding = QualityFindingRead(check=check, severity="info", evidence=EVIDENCE)
    alert = anomaly_alert(node, finding, "quality-0.1.1")
    well_written(alert.title)
    well_written(alert.description)
    assert alert.model_version == "quality-0.1.1"


def test_one_hour_is_singular():
    node = NodeRead.model_construct(id=uuid.uuid4(), farm_id=uuid.uuid4(), name="Nodo")
    finding = QualityFindingRead(
        check="soil_disconnected", severity="warning", evidence={"hours": 1.0}
    )
    assert "desde hace 1 hora." in anomaly_alert(node, finding, "q").description


@pytest.mark.parametrize("reason", list(FAILED_IRRIGATION))
def test_every_failed_irrigation_text_reads_plainly(reason):
    _, what, advice = FAILED_IRRIGATION[reason]
    well_written(what)
    well_written(advice)
