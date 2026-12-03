import uuid
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from avonitor_core.domains.devices.schemas import NodeStatusUpdate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.irrigation.models import (
    IrrigationCommand,
    IrrigationCommandEvent,
    IrrigationNodeSettings,
)
from avonitor_core.domains.irrigation.schemas import (
    AiModelCreate,
    CommandCreate,
    NodeSettingsUpdate,
    RecommendationCreate,
)
from avonitor_core.domains.irrigation.service import (
    DEFAULT_MAX_DURATION_S,
    CommandConflictError,
    DuplicateModelError,
    InvalidCommandError,
    InvalidRangeError,
    InvalidRecommendationError,
    IrrigationService,
)
from avonitor_core.domains.weather.models import WeatherRecord
from avonitor_core.domains.weather.service import PROVIDER

NOW = datetime(2026, 11, 19, 14, 0, tzinfo=UTC)
FEATURES = ["soil_moisture_pct", "irrigation_hours_24h"]


def model_data(version: str = "irrigation-0.2.0", **fields) -> AiModelCreate:
    values = {
        "name": "irrigation",
        "version": version,
        "algorithm": "gradient_boosting/temporal",
        "trained_at": NOW,
        "features": FEATURES,
        "metrics": {"recall": 0.7453},
        "threshold": 0.21,
    }
    return AiModelCreate(**{**values, **fields})


def analysis(node, model=None, **fields) -> RecommendationCreate:
    values = {
        "node_id": node.id,
        "model_id": None if model is None else model.id,
        "irrigation_recommended": model is not None,
        "probability": None if model is None else 0.83,
        "inputs": dict.fromkeys(FEATURES, 1.0),
        "trigger": "automatic",
        "reason": None if model is not None else "La inferencia no respondió",
    }
    return RecommendationCreate(**{**values, **fields})


def start(node, duration_s: int = 600, **fields) -> CommandCreate:
    values = {"node_id": node.id, "action": "start", "duration_s": duration_s, "origin": "schedule"}
    return CommandCreate(**{**values, **fields})


def test_activating_a_model_retires_the_previous_one(session):
    service = IrrigationService(session)
    old = service.register_model(model_data("irrigation-0.1.0"))
    new = service.register_model(model_data())
    assert new.is_active and new.threshold == 0.21
    assert service.active_model() == new
    assert service.activate_model(old.id).is_active
    assert service.active_model().version == "irrigation-0.1.0"


def test_a_model_can_be_registered_without_activating_it(session):
    service = IrrigationService(session)
    assert not service.register_model(model_data(), activate=False).is_active
    assert service.active_model() is None


def test_a_version_is_never_replaced(session):
    service = IrrigationService(session)
    service.register_model(model_data())
    with pytest.raises(DuplicateModelError, match="irrigation-0.2.0"):
        service.register_model(model_data(threshold=0.5))


@pytest.mark.parametrize(
    "features", [[], ["a", "a"], [" "]], ids=["vacia", "repetida", "sin-nombre"]
)
def test_model_features_must_be_a_list_of_distinct_names(features):
    with pytest.raises(ValidationError):
        model_data(features=features)


def test_recommendation_keeps_the_full_vector_and_the_latest_wins(session, node):
    service = IrrigationService(session)
    model = service.register_model(model_data())
    service.record_recommendation(analysis(node), NOW - timedelta(hours=1))
    inputs = {"soil_moisture_pct": 31.5, "irrigation_hours_24h": float("nan")}
    service.record_recommendation(analysis(node, model, inputs=inputs), NOW)
    latest = service.latest_recommendation(node.id)
    assert (latest.model_version, latest.probability, latest.created_at) == (
        "irrigation-0.2.0",
        0.83,
        NOW,
    )
    # NaN es «sin dato» en `ml/` y no cabe en JSONB.
    assert latest.inputs == {"soil_moisture_pct": 31.5, "irrigation_hours_24h": None}


def test_a_recommendation_without_model_is_kept_with_its_reason(session, node):
    service = IrrigationService(session)
    service.record_recommendation(analysis(node), NOW)
    latest = service.latest_recommendation(node.id)
    assert (latest.model_id, latest.probability, latest.irrigation_recommended) == (
        None,
        None,
        False,
    )
    assert latest.reason == "La inferencia no respondió"
    assert service.latest_recommendation(uuid.uuid4()) is None


@pytest.mark.parametrize(
    "fields",
    [{"irrigation_recommended": True}, {"reason": None}, {"probability": 0.4}],
    ids=["riega", "sin-motivo", "con-probabilidad"],
)
def test_without_model_it_never_recommends_irrigating(node, fields):
    with pytest.raises(ValidationError):
        analysis(node, **fields)


def test_inputs_must_be_the_features_of_the_model(session, node):
    service = IrrigationService(session)
    model = service.register_model(model_data())
    with pytest.raises(InvalidRecommendationError, match="faltan"):
        service.record_recommendation(analysis(node, model, inputs={"soil_moisture_pct": 1}), NOW)


def test_settings_default_when_the_node_was_never_adjusted(session, nodes):
    service = IrrigationService(session)
    session.add(
        IrrigationNodeSettings(node_id=nodes[1].id, automatic_mode=True, max_duration_s=900)
    )
    session.commit()
    default = service.node_settings(nodes[0].id)
    assert (default.automatic_mode, default.max_duration_s, default.updated_at) == (
        False,
        DEFAULT_MAX_DURATION_S,
        None,
    )
    assert default.soil_moisture_trigger_pct == 45.0
    adjusted = service.node_settings(nodes[1].id)
    assert (adjusted.automatic_mode, adjusted.max_duration_s) == (True, 900)
    assert adjusted.updated_at is not None


def test_settings_change_only_what_is_sent_and_keep_who_changed_them(session, node, user):
    service = IrrigationService(session)
    first = service.update_node_settings(node.id, NodeSettingsUpdate(automatic_mode=True), user.id)
    # Lo no enviado queda de fábrica.
    assert (first.automatic_mode, first.max_duration_s, first.updated_by) == (True, 3600, user.id)
    changes = NodeSettingsUpdate(max_duration_s=900, nominal_flow_lpm=4.5)
    second = service.update_node_settings(node.id, changes, user.id)
    assert (second.automatic_mode, second.max_duration_s, second.nominal_flow_lpm) == (
        True,
        900,
        4.5,
    )
    cleared = service.update_node_settings(
        node.id, NodeSettingsUpdate(nominal_flow_lpm=None), user.id
    )
    assert (cleared.nominal_flow_lpm, cleared.max_duration_s) == (None, 900)


@pytest.mark.parametrize(
    "fields",
    [
        {"max_duration_s": 59},
        {"max_duration_s": 3601},
        {"soil_moisture_trigger_pct": 4.9},
        {"read_interval_s": 9},
        {"nominal_flow_lpm": 0},
        {"nominal_flow_lpm": 200.1},
        {"automatic_mode": None},
        {"max_duration_s": None},
        {"node_id": "otro"},
    ],
)
def test_settings_out_of_range_or_emptied_are_refused(fields):
    with pytest.raises(ValidationError):
        NodeSettingsUpdate(**fields)


def test_a_command_is_stored_pending(session, node, user):
    command = IrrigationService(session).create_command(
        start(node, 60, origin="manual", requested_by=user.id), NOW
    )
    assert (command.status, command.issued_at, command.duration_s) == ("pending", NOW, 60)


@pytest.mark.parametrize(
    "fields",
    [
        {"duration_s": None},
        {"action": "stop"},
        {"duration_s": 59, "origin": "manual", "requested_by": uuid.uuid4()},
        {"origin": "manual"},
        {"requested_by": uuid.uuid4()},
        {"duration_s": 3601},
    ],
    ids=[
        "start-sin-duracion",
        "stop-con-duracion",
        "manual-corto",
        "manual-sin-autor",
        "programado-con-autor",
        "mas-de-una-hora",
    ],
)
def test_unsafe_commands_are_refused_before_the_database(node, fields):
    with pytest.raises(ValidationError):
        start(node, **fields)


def test_a_start_never_exceeds_the_node_limit(session, node):
    session.add(IrrigationNodeSettings(node_id=node.id, max_duration_s=300))
    session.commit()
    service = IrrigationService(session)
    with pytest.raises(InvalidCommandError, match="300 s"):
        service.create_command(start(node, 301), NOW)
    assert service.create_command(start(node, 300), NOW).status == "pending"


def test_automatic_irrigation_needs_a_model_that_said_yes(session, nodes):
    node, other = nodes
    service = IrrigationService(session)
    model = service.register_model(model_data())
    failed = service.record_recommendation(analysis(node), NOW)
    said_no = service.record_recommendation(
        analysis(node, model, irrigation_recommended=False), NOW
    )
    said_yes = service.record_recommendation(analysis(node, model), NOW)
    automatic = {"origin": "automatic"}
    for recommendation_id in (None, failed.id, said_no.id):
        with pytest.raises(InvalidCommandError):
            service.create_command(
                start(node, recommendation_id=recommendation_id, **automatic), NOW
            )
    with pytest.raises(InvalidCommandError, match="no es de este nodo"):
        service.create_command(start(other, recommendation_id=said_yes.id, **automatic), NOW)
    command = service.create_command(start(node, recommendation_id=said_yes.id, **automatic), NOW)
    assert command.recommendation_id == said_yes.id


def set_online(session, node, online: bool = True, valve_open: bool | None = False) -> None:
    DeviceService(session).update_status(
        node.id, NodeStatusUpdate(online=online, valve_open=valve_open, received_at=NOW)
    )


def manual(node, user, action: str = "start", duration_s: int | None = 300) -> CommandCreate:
    return CommandCreate(
        node_id=node.id, action=action, duration_s=duration_s, origin="manual", requested_by=user.id
    )


def test_a_disconnected_node_gets_no_order(session, nodes, user):
    never_seen, offline = nodes
    set_online(session, offline, online=False)
    service = IrrigationService(session)
    for node in (never_seen, offline):
        for action, duration_s in (("start", 300), ("stop", None)):
            with pytest.raises(CommandConflictError, match="desconectado"):
                service.request_command(manual(node, user, action, duration_s), NOW)
    assert service.command_history([n.id for n in nodes], 10) == []


def test_a_second_start_is_refused_while_the_node_irrigates(session, node, user):
    set_online(session, node)
    service = IrrigationService(session)
    first = service.request_command(manual(node, user), NOW)
    assert service.active_command(node.id, NOW).command_id == first.command_id
    with pytest.raises(CommandConflictError, match="ya está regando"):
        service.request_command(manual(node, user), NOW + timedelta(minutes=1))
    # Apagar siempre se puede; y cumplida la duración, se puede volver a regar.
    assert service.request_command(manual(node, user, "stop", None), NOW).status == "pending"
    later = NOW + timedelta(seconds=301)
    assert service.active_command(node.id, later) is None
    assert service.request_command(manual(node, user), later).status == "pending"


def test_an_open_valve_reported_by_the_node_blocks_a_start(session, node, user):
    set_online(session, node, valve_open=True)
    with pytest.raises(CommandConflictError):
        IrrigationService(session).request_command(manual(node, user), NOW)


def test_a_requested_order_keeps_the_node_limit(session, node, user):
    set_online(session, node)
    session.add(IrrigationNodeSettings(node_id=node.id, max_duration_s=120))
    session.commit()
    with pytest.raises(InvalidCommandError, match="120 s"):
        IrrigationService(session).request_command(manual(node, user, duration_s=300), NOW)


def test_the_history_shows_each_order_with_the_state_of_its_acks(session, nodes):
    node, other = nodes
    done = irrigate(
        session, node, NOW - timedelta(hours=2), 600, ("accepted", 0), ("completed", 10)
    )
    refused = irrigate(session, node, NOW - timedelta(hours=1), 600)
    session.add(
        IrrigationCommandEvent(
            command_id=refused.command_id, status="rejected", detail="busy", received_at=NOW
        )
    )
    session.commit()
    waiting = irrigate(session, node, NOW, 600)
    irrigate(session, other, NOW, 600)
    history = IrrigationService(session).command_history([node.id], 10)
    assert [(c.command_id, c.status, c.detail) for c in history] == [
        (waiting.command_id, "pending", None),
        (refused.command_id, "rejected", "busy"),
        (done.command_id, "completed", None),
    ]
    assert len(IrrigationService(session).command_history([node.id], 2)) == 2


def test_the_status_shows_the_running_order_and_the_water_of_the_day(session, node, user):
    set_online(session, node, valve_open=None)
    session.add(IrrigationNodeSettings(node_id=node.id, nominal_flow_lpm=6))
    # Riegos cerrados con sus litros: uno de hoy en la finca y otro de ayer.
    for hours_ago, liters in ((3, 12.5), (20, 99)):
        session.add(
            IrrigationCommand(
                node_id=node.id,
                action="start",
                duration_s=300,
                origin="schedule",
                issued_at=NOW - timedelta(hours=hours_ago),
                finished_at=NOW - timedelta(hours=hours_ago) + timedelta(minutes=5),
                end_reason="completed",
                water_volume_l=liters,
                water_volume_source="estimated",
            )
        )
    session.commit()
    service = IrrigationService(session)
    idle = service.irrigation_status(node.id, NOW)
    assert (idle.online, idle.valve_open, idle.active_command, idle.water_today_l) == (
        True,
        False,
        None,
        12.5,
    )
    command = service.request_command(manual(node, user, duration_s=600), NOW)
    pending = service.irrigation_status(node.id, NOW)
    # Sin ack la válvula sigue cerrada: el nodo aún no recibió la orden.
    assert (pending.valve_open, pending.active_command.status) == (False, "pending")
    session.add(
        IrrigationCommandEvent(command_id=command.command_id, status="accepted", received_at=NOW)
    )
    session.commit()
    running = service.irrigation_status(node.id, NOW + timedelta(minutes=2))
    assert running.valve_open
    assert running.active_command.ends_at == NOW + timedelta(minutes=10)
    assert running.active_command.water_volume_l == 12.0
    assert running.water_today_l == 24.5


def forecast_rain(session, node, probability_pct: float, issued_at: datetime) -> None:
    """Pronóstico de 24 h emitido en `issued_at` con esa probabilidad en una sola hora."""
    first = issued_at.replace(minute=0) + timedelta(hours=1)
    for step in range(24):
        session.add(
            WeatherRecord(
                farm_id=node.farm_id,
                record_type="forecast",
                source=PROVIDER,
                observed_at=first + timedelta(hours=step),
                forecast_issued_at=issued_at,
                forecast_horizon_h=step + 1,
                fetched_at=issued_at,
                precipitation_probability_pct=probability_pct if step == 5 else 10,
            )
        )
    session.commit()


def test_without_forecast_the_status_does_not_warn_about_rain(session, node):
    set_online(session, node)
    status = IrrigationService(session).irrigation_status(node.id, NOW)
    assert (status.rain_probability_pct, status.rain_blocks_irrigation) == (None, False)


@pytest.mark.parametrize(("probability", "blocks"), [(69.9, False), (70.0, True), (85.0, True)])
def test_the_status_says_when_rain_vetoes_irrigation(session, node, probability, blocks):
    # El mismo umbral del veto de la recomendación (DEC-004), para que la pantalla de Riego
    # avise justo cuando el modo automático no regaría.
    set_online(session, node)
    forecast_rain(session, node, probability, NOW - timedelta(hours=2))
    status = IrrigationService(session).irrigation_status(node.id, NOW + timedelta(minutes=20))
    assert (status.rain_probability_pct, status.rain_blocks_irrigation) == (probability, blocks)


def irrigate(session, node, began: datetime, duration_s: int, *acks, finished_at=None):
    """Orden `start` emitida en `began` con sus acks `(estado, minutos después)`."""
    command = IrrigationService(session).create_command(start(node, duration_s), began)
    for status, minutes in acks:
        session.add(
            IrrigationCommandEvent(
                command_id=command.command_id,
                status=status,
                received_at=began + timedelta(minutes=minutes),
            )
        )
    if finished_at is not None:
        row = session.get(IrrigationCommand, command.command_id)
        row.finished_at, row.end_reason = finished_at, "stopped_by_user"
    session.commit()
    return command


def irrigated_seconds(session, node, start: datetime, end: datetime) -> list[int]:
    hours = IrrigationService(session).irrigation_by_hour(node.id, start, end)
    assert all(h.irrigated == (h.irrigated_s > 0) for h in hours)
    return [h.irrigated_s for h in hours]


def test_an_hour_is_irrigated_only_if_the_node_accepted_the_order(session, nodes):
    node, other = nodes
    day = NOW - timedelta(hours=6)
    irrigate(session, node, day, 600)  # pendiente: nunca salió
    irrigate(session, node, day + timedelta(hours=1), 600, ("rejected", 0))
    irrigate(session, node, day + timedelta(hours=2), 600, ("accepted", 0), ("completed", 10))
    irrigate(session, other, day + timedelta(hours=3), 600, ("accepted", 0))
    assert irrigated_seconds(session, node, day, day + timedelta(hours=4)) == [0, 0, 600, 0]


def test_irrigation_starts_with_the_ack_and_ends_at_the_first_end(session, node):
    day = NOW - timedelta(hours=6)
    # El ingestor la envió 50 min tarde y el nodo la terminó antes con `completed`.
    irrigate(session, node, day, 1800, ("accepted", 50), ("completed", 60), ("completed", 70))
    # Sin `completed`: cuenta hasta `finished_at` (cortada por el usuario a los 5 min).
    stopped = day + timedelta(hours=2, minutes=5)
    irrigate(session, node, day + timedelta(hours=2), 1800, ("accepted", 0), finished_at=stopped)
    assert irrigated_seconds(session, node, day, day + timedelta(hours=3)) == [600, 0, 300]


def test_an_order_without_completion_counts_until_its_duration(session, node):
    began = NOW - timedelta(minutes=30)
    irrigate(session, node, began, 3600, ("accepted", 0))
    # Empezó a las 13:30 y el nodo corta a las 14:30 aunque se pierda el ack.
    assert irrigated_seconds(session, node, NOW - timedelta(hours=1), NOW + timedelta(hours=1)) == [
        1800,
        1800,
    ]


def test_irrigation_that_began_before_the_range_still_counts(session, node):
    irrigate(session, node, NOW - timedelta(minutes=20), 3600, ("accepted", 0))
    assert irrigated_seconds(session, node, NOW, NOW + timedelta(hours=1)) == [2400]


def test_overlapping_orders_do_not_count_twice(session, node):
    irrigate(session, node, NOW, 1200, ("accepted", 0))
    irrigate(session, node, NOW + timedelta(minutes=10), 1200, ("accepted", 0))
    assert irrigated_seconds(session, node, NOW, NOW + timedelta(hours=1)) == [1800]


@pytest.mark.parametrize("hours", [0, -1, 24 * 32])
def test_the_hour_range_must_be_positive_and_bounded(session, node, hours):
    with pytest.raises(InvalidRangeError):
        IrrigationService(session).irrigation_by_hour(node.id, NOW, NOW + timedelta(hours=hours))


def test_analysis_totals_count_runs_and_recommendations_in_the_period(session, node):
    service = IrrigationService(session)
    model = service.register_model(model_data())
    service.record_recommendation(analysis(node), NOW - timedelta(hours=2))
    service.record_recommendation(analysis(node, model), NOW - timedelta(minutes=30))
    service.record_recommendation(analysis(node), NOW)
    totals = service.analysis_totals([node.id], NOW - timedelta(hours=1), NOW)
    assert (totals.runs, totals.recommended) == (2, 1)
    assert service.analysis_totals([], NOW, NOW).runs == 0
