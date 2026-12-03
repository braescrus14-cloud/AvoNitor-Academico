"""Ficha del modelo vigente (`GET /analysis/model`)."""

import uuid
from datetime import UTC, datetime, timedelta

from avonitor_core.domains.irrigation.model_card import SCHEDULE, model_card, next_run_at
from avonitor_core.domains.irrigation.schemas import AiModelRead

NOW = datetime(2026, 11, 21, 14, 0, tzinfo=UTC)


def test_the_next_run_is_half_an_hour_after_the_last_scheduled_one():
    last = NOW - timedelta(minutes=12)
    assert next_run_at(last, NOW) == last + SCHEDULE
    # SQLite entrega la hora sin zona; se toma como UTC.
    assert next_run_at(last.replace(tzinfo=None), NOW) == last + SCHEDULE


def test_without_runs_or_with_a_stopped_scheduler_there_is_no_next_run():
    assert next_run_at(None, NOW) is None
    assert next_run_at(NOW - SCHEDULE, NOW) is None
    assert next_run_at(NOW - timedelta(hours=3), NOW) is None


def test_a_model_without_metrics_gives_an_empty_dict():
    model = AiModelRead(
        id=uuid.uuid4(),
        name="irrigation",
        version="irrigation-0.2.0",
        algorithm="gradient_boosting",
        trained_at=None,
        features=["soil_moisture_pct"],
        metrics=None,
        threshold=0.21,
        is_active=True,
    )
    card = model_card(model, NOW - timedelta(minutes=5), NOW)
    assert card.metrics == {}
    assert card.next_run_at == NOW + timedelta(minutes=25)
