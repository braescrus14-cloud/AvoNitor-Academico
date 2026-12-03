"""Riegos a mano: se anotan, se listan, se borran y cuentan como riego en la serie horaria.

El caso que los motivó: un riego con manguera subió el suelo de golpe y el detector de calidad
lo tomó por falla de la sonda (`soil_jump`), porque la serie no decía que hubo riego.
"""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from avonitor_core.domains.auth.models import User
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.irrigation.models import HandWatering
from avonitor_core.domains.irrigation.schemas import HandWateringCreate
from avonitor_core.domains.irrigation.service import (
    HandWateringForbiddenError,
    HandWateringNotFoundError,
    InvalidHandWateringError,
    InvalidRangeError,
    IrrigationService,
)

NOW = datetime(2026, 11, 25, 14, 0, tzinfo=UTC)


def watering(node, author, minutes_ago: int = 0, **values) -> HandWateringCreate:
    fields = {
        "farm_id": node.farm_id,
        "node_id": node.id,
        "recorded_by": author.id,
        "watered_at": NOW - timedelta(minutes=minutes_ago),
    }
    return HandWateringCreate(**{**fields, **values})


def hours_of(session, node, start: datetime, hours: int = 1):
    return IrrigationService(session).irrigation_by_hour(
        node.id, start, start + timedelta(hours=hours)
    )


def test_a_hand_watering_without_duration_marks_its_hour_as_irrigated(session, node, user):
    service = IrrigationService(session)
    service.record_hand_watering(watering(node, user, minutes_ago=90), NOW)
    rows = hours_of(session, node, NOW - timedelta(hours=3), hours=3)
    # Regó a las 12:30: va regada la hora 12:00 y no se inventan segundos.
    assert [(r.irrigated, r.irrigated_s) for r in rows] == [(False, 0), (True, 0), (False, 0)]


def test_a_hand_watering_with_duration_adds_its_seconds_across_hours(session, nodes, user):
    node, other = nodes
    service = IrrigationService(session)
    service.record_hand_watering(watering(node, user, minutes_ago=70, duration_min=20), NOW)
    rows = hours_of(session, node, NOW - timedelta(hours=3), hours=3)
    # De 12:50 a 13:10: diez minutos en cada hora.
    assert [(r.irrigated, r.irrigated_s) for r in rows] == [(False, 0), (True, 600), (True, 600)]
    assert not any(r.irrigated for r in hours_of(session, other, NOW - timedelta(hours=2), 3))


def test_the_hourly_series_sees_the_hand_watering(session, node, user):
    IrrigationService(session).record_hand_watering(watering(node, user, minutes_ago=30), NOW)
    series = IrrigationService(session).hourly_inputs(node.id, NOW)
    assert [row.irrigated for row in series.hours[-2:]] == [True, False]


def test_a_hand_watering_cannot_be_in_the_future(session, node, user):
    future = watering(node, user, minutes_ago=-1)
    with pytest.raises(InvalidHandWateringError):
        IrrigationService(session).record_hand_watering(future, NOW)


def test_a_hand_watering_from_long_ago_is_not_accepted(session, node, user):
    """Uno de hace meses cambiaría la serie y el dataset que ya vio el modelo."""
    old = watering(node, user, minutes_ago=8 * 24 * 60)
    with pytest.raises(InvalidHandWateringError, match="últimos 7 días"):
        IrrigationService(session).record_hand_watering(old, NOW)
    recent = watering(node, user, minutes_ago=6 * 24 * 60)
    assert IrrigationService(session).record_hand_watering(recent, NOW).id


@pytest.mark.parametrize(
    "values",
    [
        {"duration_min": 0},
        {"duration_min": 241},
        {"water_l": 0},
        {"water_l": 1000.1},
        {"water_l": "12.34"},
        {"notes": "x" * 201},
        {"notes": "con \x00"},
    ],
)
def test_out_of_range_hand_waterings_are_refused_before_the_database(node, user, values):
    with pytest.raises(ValidationError):
        watering(node, user, **values)


def test_the_table_refuses_a_node_of_another_farm_and_bad_amounts(session, node, user):
    for fields in ({"farm_id": uuid.uuid4()}, {"duration_min": 0}, {"water_l": 0}):
        values = {"node_id": node.id, "farm_id": node.farm_id, "recorded_by": user.id}
        session.add(HandWatering(**{**values, "watered_at": NOW, **fields}))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()


def test_hand_waterings_are_listed_newest_first_by_node_and_range(session, nodes, user):
    node, other = nodes
    service = IrrigationService(session)
    for minutes_ago in (300, 10, 120):
        service.record_hand_watering(watering(node, user, minutes_ago, water_l=15.5), NOW)
    service.record_hand_watering(watering(other, user, 5, notes="  "), NOW)
    farm = [node.farm_id]
    listed = service.hand_waterings(farm, limit=10, node_id=node.id)
    assert [NOW - w.watered_at for w in listed] == [timedelta(minutes=m) for m in (10, 120, 300)]
    assert (listed[0].water_l, listed[0].recorded_by) == (15.5, user.id)
    in_range = service.hand_waterings(
        farm, 10, node.id, start=NOW - timedelta(hours=3), end=NOW - timedelta(hours=1)
    )
    assert [NOW - w.watered_at for w in in_range] == [timedelta(minutes=120)]
    assert [w.notes for w in service.hand_waterings(farm, limit=1)] == [None]
    assert service.hand_waterings([uuid.uuid4()], 10) == service.hand_waterings([], 10) == []
    with pytest.raises(InvalidRangeError):
        service.hand_waterings(farm, 10, start=NOW, end=NOW - timedelta(hours=1))


def test_only_its_author_or_an_admin_deletes_a_hand_watering(session, node, user):
    farmer = AuthService(session)._role("farmer")
    colleague = User(role_id=farmer.id, name="Luis", email="luis@finca.co", status="disabled")
    session.add(colleague)
    session.commit()
    service = IrrigationService(session)
    saved = service.record_hand_watering(watering(node, user), NOW)
    farm = {node.farm_id}
    with pytest.raises(HandWateringNotFoundError):
        service.delete_hand_watering(saved.id, {uuid.uuid4()}, user.id, may_delete_any=True)
    with pytest.raises(HandWateringForbiddenError):
        service.delete_hand_watering(saved.id, farm, colleague.id, may_delete_any=False)
    service.delete_hand_watering(saved.id, farm, colleague.id, may_delete_any=True)
    assert service.hand_waterings(list(farm), 10) == []
    mine = service.record_hand_watering(watering(node, user), NOW)
    service.delete_hand_watering(mine.id, farm, user.id, may_delete_any=False)
    with pytest.raises(HandWateringNotFoundError):
        service.delete_hand_watering(mine.id, farm, user.id, may_delete_any=False)
