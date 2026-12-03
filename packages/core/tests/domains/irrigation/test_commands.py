import uuid
from datetime import UTC, datetime, timedelta

from avonitor_core.domains.irrigation.commands import (
    ack_state,
    close,
    ends_at,
    farm_day_start,
    is_running,
    liters_so_far,
)
from avonitor_core.domains.irrigation.models import IrrigationCommand, IrrigationCommandEvent

NOW = datetime(2026, 11, 21, 14, 0, tzinfo=UTC)


def order(issued_minutes_ago: int, duration_s: int = 600, **fields) -> IrrigationCommand:
    values = {
        "command_id": uuid.uuid4(),
        "action": "start",
        "duration_s": duration_s,
        "origin": "schedule",
        "issued_at": NOW - timedelta(minutes=issued_minutes_ago),
    }
    return IrrigationCommand(**{**values, **fields})


def ack(status: str, minutes_ago: int, detail: str | None = None) -> IrrigationCommandEvent:
    return IrrigationCommandEvent(
        status=status, detail=detail, received_at=NOW - timedelta(minutes=minutes_ago)
    )


def test_without_acks_the_order_is_pending():
    assert ack_state([]) == ("pending", None)


def test_a_late_resent_accepted_does_not_reopen_a_completed_order():
    events = [ack("accepted", 9), ack("completed", 2, "fin"), ack("accepted", 1)]
    assert ack_state(events) == ("completed", "fin")


def test_a_rejection_keeps_the_reason_of_the_node():
    assert ack_state([ack("rejected", 1, "busy")]) == ("rejected", "busy")


def test_a_pending_start_runs_until_its_duration_from_issue():
    assert is_running(order(5, duration_s=600), [], NOW)
    assert not is_running(order(11, duration_s=600), [], NOW)


def test_an_accepted_start_counts_from_the_first_ack():
    # Emitida hace 15 min con 10 min de riego, pero el nodo la aceptó hace 5: sigue regando.
    events = [ack("accepted", 5), ack("accepted", 4)]
    assert is_running(order(15, duration_s=600), events, NOW)
    assert not is_running(order(15, duration_s=600), [ack("accepted", 11)], NOW)


def test_closed_rejected_completed_or_stop_orders_are_not_running():
    assert not is_running(order(1), [ack("rejected", 0)], NOW)
    assert not is_running(order(1), [ack("accepted", 1), ack("completed", 0)], NOW)
    assert not is_running(order(1, finished_at=NOW, end_reason="stopped_by_user"), [], NOW)
    assert not is_running(order(1, action="stop", duration_s=None), [], NOW)


def test_the_end_counts_from_the_first_accepted():
    assert ends_at(order(15, duration_s=600), [ack("accepted", 5)]) == NOW + timedelta(minutes=5)
    assert ends_at(order(2, duration_s=600), []) == NOW + timedelta(minutes=8)


def test_liters_are_time_with_the_valve_open_times_the_nominal_flow():
    running = order(10, duration_s=600)
    # 4,5 L/min durante los 2 min desde que el nodo aceptó.
    assert liters_so_far(running, [ack("accepted", 2)], NOW, 4.5) == 9.0
    # Sin ack la válvula no se ha abierto, y pasada la duración no se suma más.
    assert liters_so_far(running, [], NOW, 4.5) == 0.0
    assert liters_so_far(order(30, duration_s=600), [ack("accepted", 30)], NOW, 4.5) == 45.0
    assert liters_so_far(running, [ack("accepted", 2)], NOW, None) is None


def test_today_starts_at_midnight_in_the_farm_not_in_utc():
    # 03:00 UTC del 21 son las 22:00 del 20 en Colombia: «hoy» empezó el 20 a las 05:00 UTC.
    late_evening = datetime(2026, 11, 21, 3, 0, tzinfo=UTC)
    assert farm_day_start(late_evening) == datetime(2026, 11, 20, 5, 0, tzinfo=UTC)
    assert farm_day_start(NOW) == datetime(2026, 11, 21, 5, 0, tzinfo=UTC)


def test_closing_keeps_the_end_after_the_issue_and_liters_only_if_opened():
    early_ack = order(0, duration_s=600)
    close(early_ack, [], NOW - timedelta(seconds=5), "expired", 6.0)
    assert (early_ack.finished_at, early_ack.water_volume_l) == (NOW, None)
