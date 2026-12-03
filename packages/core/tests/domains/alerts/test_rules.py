"""Cuándo una lectura cruza una regla con umbral (RF-12)."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from avonitor_core.domains.alerts.rules import (
    RECOVERED,
    crossed_value,
    spanish_number,
)
from avonitor_core.domains.alerts.schemas import AlertRuleRead
from avonitor_core.domains.telemetry.schemas import TelemetryReadingRead

NOW = datetime(2026, 11, 21, 14, 0, tzinfo=UTC)


def rule(operator: str, threshold: float) -> AlertRuleRead:
    return AlertRuleRead(
        id=uuid.uuid4(),
        farm_id=uuid.uuid4(),
        node_id=None,
        name="Calor",
        metric_key="air_temperature_c",
        operator=operator,
        threshold_value=threshold,
        severity="warning",
        is_active=True,
        created_at=NOW,
    )


def reading(temperature: str | None) -> TelemetryReadingRead:
    return TelemetryReadingRead(
        id=1,
        node_id=uuid.uuid4(),
        observed_at=NOW,
        received_at=NOW,
        schema_version="telemetry.v2",
        air_temperature_c=None if temperature is None else Decimal(temperature),
    )


@pytest.mark.parametrize(
    ("operator", "temperature", "crossed"),
    [
        (">=", "30.0", 30.0),
        (">=", "29.9", None),
        (">", "30.0", None),
        ("<=", "4.0", 4.0),
        ("<", "4.0", None),
        (">=", None, None),
    ],
)
def test_the_value_crosses_only_past_the_threshold(operator, temperature, crossed):
    assert crossed_value(
        rule(operator, 30.0 if ">" in operator else 4.0), reading(temperature)
    ) == (crossed)


def test_recovered_is_the_exact_opposite():
    # Un valor en el umbral exacto está o fuera o normal, nunca en los dos.
    for operator, opposite in RECOVERED.items():
        assert RECOVERED[opposite] == operator


@pytest.mark.parametrize(
    ("value", "decimals", "text"),
    [(36.14, 1, "36,1"), (40.0, 1, "40,0"), (45.0, None, "45"), (7.5, None, "7,5")],
)
def test_numbers_use_a_decimal_comma(value, decimals, text):
    assert spanish_number(value, decimals) == text
