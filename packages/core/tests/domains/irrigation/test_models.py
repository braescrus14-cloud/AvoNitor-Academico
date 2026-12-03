"""Restricciones de las tablas de riego: la base es la segunda barrera tras el servicio."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from avonitor_core.domains.irrigation.models import (
    AiModel,
    IrrigationCommand,
    Recommendation,
)

NOW = datetime(2026, 11, 19, 14, tzinfo=UTC)


def ai_model(version: str = "irrigation-0.2.0", **fields) -> AiModel:
    values = {
        "name": "irrigation",
        "version": version,
        "algorithm": "gradient_boosting/temporal",
        "features": ["soil_moisture_pct"],
        "threshold": Decimal("0.21"),
    }
    return AiModel(**{**values, **fields})


def recommendation(node, **fields) -> Recommendation:
    values = {
        "irrigation_recommended": False,
        "inputs": {"soil_moisture_pct": 40.0},
        "trigger": "automatic",
        "reason": "Sin modelo activo",
    }
    return Recommendation(node_id=node.id, **{**values, **fields})


def command(node, **fields) -> IrrigationCommand:
    values = {"action": "start", "duration_s": 600, "origin": "automatic", "issued_at": NOW}
    return IrrigationCommand(node_id=node.id, **{**values, **fields})


def test_only_one_active_model_per_task(session):
    session.add_all(
        [
            ai_model(is_active=True),
            ai_model("irrigation-0.1.0", is_active=False),
            ai_model("pests-0.1.0", name="pests", is_active=True),
        ]
    )
    session.commit()
    session.add(ai_model("irrigation-0.3.0", is_active=True))
    with pytest.raises(IntegrityError):
        session.commit()


def test_model_threshold_is_a_probability(session):
    session.add(ai_model(threshold=Decimal("1.5")))
    with pytest.raises(IntegrityError):
        session.commit()


@pytest.mark.parametrize(
    "fields",
    [
        {"irrigation_recommended": True},
        {"reason": None},
        {"probability": Decimal("0.5")},
    ],
    ids=["riega-sin-modelo", "sin-motivo", "probabilidad-sin-modelo"],
)
def test_a_recommendation_without_model_never_irrigates_and_says_why(session, node, fields):
    session.add(recommendation(node, **fields))
    with pytest.raises(IntegrityError):
        session.commit()


@pytest.mark.parametrize(
    "fields",
    [
        {"duration_s": None},
        {"origin": "manual", "duration_s": 30},
        {"duration_s": 3601},
        {"origin": "manual"},
        {"finished_at": NOW},
        {"water_volume_l": Decimal("10")},
    ],
    ids=[
        "sin-duracion",
        "manual-corto",
        "mas-de-una-hora",
        "manual-sin-autor",
        "fin-sin-motivo",
        "litros-sin-fuente",
    ],
)
def test_database_rejects_unsafe_or_inconsistent_commands(session, node, fields):
    session.add(command(node, **fields))
    with pytest.raises(IntegrityError):
        session.commit()


def test_a_command_cannot_cite_a_recommendation_of_another_node(session, nodes):
    other = recommendation(nodes[1])
    session.add(other)
    session.commit()
    session.add(command(nodes[0], recommendation_id=other.id))
    with pytest.raises(IntegrityError):
        session.commit()
