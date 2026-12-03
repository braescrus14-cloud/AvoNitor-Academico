import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from avonitor_core.domains.auth import passwords
from avonitor_core.domains.auth.schemas import AdminCreate, UserCreate
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import FarmCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.telemetry.history import InvalidRangeError
from avonitor_core.domains.telemetry.models import RejectedReading, TelemetryReading
from avonitor_core.domains.telemetry.repository import TelemetryRepository
from avonitor_core.domains.telemetry.schemas import (
    REJECTION_DETAIL_MAX_CHARS,
    REJECTION_FIELD_MAX_CHARS,
    REJECTION_SCHEMA_MAX_CHARS,
    ManualReadingCreate,
    RejectedReadingCreate,
    TelemetryReadingCreate,
)
from avonitor_core.domains.telemetry.service import (
    InvalidManualReadingError,
    TelemetryService,
    count_missing,
    typical_interval_s,
)

T0 = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)


def reading(node_id, minute: int = 0, seq: int | None = 1, **values) -> TelemetryReadingCreate:
    return TelemetryReadingCreate(
        node_id=node_id,
        observed_at=T0 + timedelta(minutes=minute),
        received_at=T0 + timedelta(minutes=minute, seconds=2),
        seq=seq,
        schema_version="telemetry.v2",
        soil_moisture_pct=values.pop("soil_moisture_pct", Decimal("38.5")),
        **values,
    )


def test_readings_are_stored_and_listed_newest_first(session, node_id):
    service = TelemetryService(session)
    for minute in range(3):
        assert not service.record_reading(reading(node_id, minute, seq=minute)).duplicate
    latest = service.latest_readings(node_id, limit=2)
    assert [r.seq for r in latest] == [2, 1]


@pytest.mark.parametrize("seq", [7, None])
def test_qos1_redelivery_is_not_stored_twice(session, node_id, seq):
    service = TelemetryService(session)
    first = service.record_reading(reading(node_id, seq=seq))
    again = service.record_reading(reading(node_id, seq=seq))
    assert again == first.model_copy(update={"duplicate": True})
    assert len(service.latest_readings(node_id)) == 1


def test_same_message_saved_by_another_ingestor_meanwhile_is_a_duplicate(
    session, node_id, monkeypatch
):
    # Atlas y Hermes reciben el mismo mensaje: el segundo lo busca antes de que el primero
    # lo guarde y choca con la restricción única. Antes quedaba como descarte `out_of_range`.
    service = TelemetryService(session)
    first = service.record_reading(reading(node_id, seq=4))
    find = TelemetryRepository.find_message
    missed = []

    def not_yet_saved(self, *args):
        if not missed:
            missed.append(True)
            return None
        return find(self, *args)

    monkeypatch.setattr(TelemetryRepository, "find_message", not_yet_saved)
    again = service.record_reading(reading(node_id, seq=4))
    assert again == first.model_copy(update={"duplicate": True})
    assert len(service.latest_readings(node_id)) == 1


def test_counter_reset_after_reboot_is_a_new_reading(session, node_id):
    service = TelemetryService(session)
    service.record_reading(reading(node_id, minute=0, seq=0))
    assert not service.record_reading(reading(node_id, minute=5, seq=0)).duplicate


def test_database_also_blocks_a_repeated_message(session, node_id):
    # Segunda barrera si alguien escribe sin pasar por el servicio.
    for _ in range(2):
        session.add(TelemetryReading(**reading(node_id, seq=3).model_dump()))
    with pytest.raises(IntegrityError):
        session.commit()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("soil_moisture_pct", 100.1),
        ("soil_adc_raw", 4096),
        ("air_temperature_c", -20.1),
        ("air_humidity_pct", -1),
        ("battery_v", -0.1),
        ("seq", -1),
        # Lo que el contrato acepta pero no cabe en la columna (BIGINT, NUMERIC(6,3), INTEGER).
        ("seq", 2**63),
        ("battery_v", Decimal("1000")),
        ("battery_v", Decimal("999.9996")),
        ("rssi_dbm", 2**31),
        ("rssi_dbm", -(2**31) - 1),
        ("sensors", {"suelo\x00": 1.0}),
    ],
)
def test_out_of_range_values_are_rejected(node_id, field, value):
    with pytest.raises(ValidationError, match=field):
        reading(node_id, **{field: value})


def test_database_check_is_the_second_barrier_for_ranges(session, node_id):
    row = reading(node_id).model_dump() | {"soil_moisture_pct": Decimal("150")}
    session.add(TelemetryReading(**row))
    with pytest.raises(IntegrityError):
        session.commit()


def test_rejected_message_from_unknown_node_is_kept_with_its_reason(session):
    TelemetryService(session).reject_reading(
        RejectedReadingCreate(
            mqtt_farm_id="finca-uts",
            mqtt_node_id="nodo-99",
            received_at=T0,
            reason="unknown_node",
            detail="x" * 1000,
        )
    )
    saved = session.query(RejectedReading).one()
    assert (saved.node_id, saved.reason) == (None, "unknown_node")
    assert len(saved.detail) == REJECTION_DETAIL_MAX_CHARS


def test_rejected_texts_from_the_bad_message_fit_their_columns(session):
    # `field` y `schema_version` salen del mensaje malo: el descarte no puede fallar por ellos.
    TelemetryService(session).reject_reading(
        RejectedReadingCreate(
            mqtt_farm_id="finca-uts",
            mqtt_node_id="nodo-01",
            received_at=T0,
            reason="schema_mismatch",
            field="sensors." + "k" * 200,
            schema_version="telemetry.v2" + "x" * 100,
            detail="error\x00",
        )
    )
    saved = session.query(RejectedReading).one()
    assert len(saved.field) == REJECTION_FIELD_MAX_CHARS
    assert len(saved.schema_version) == REJECTION_SCHEMA_MAX_CHARS
    assert saved.detail == "error"


def test_unknown_rejection_reason_is_refused():
    with pytest.raises(ValidationError):
        RejectedReadingCreate(
            mqtt_farm_id="finca-uts", mqtt_node_id="nodo-01", received_at=T0, reason="timeout"
        )


@pytest.mark.parametrize(
    ("seqs", "missing"),
    [([], 0), ([5], 0), ([1, 2, 3], 0), ([1, 2, 5], 2), ([10, 11, 0, 1, 3], 1)],
)
def test_missing_messages_count_gaps_and_restart_after_reboot(seqs, missing):
    assert count_missing(seqs) == missing


def test_packet_loss_since_a_moment(session, node_id):
    service = TelemetryService(session)
    for minute, seq in [(0, 1), (1, 2), (3, 4), (4, None)]:
        service.record_reading(reading(node_id, minute, seq=seq))
    loss = service.packet_loss(node_id, since=T0)
    assert (loss.received, loss.missing, loss.loss_pct) == (3, 1, 25.0)
    assert service.packet_loss(node_id, since=T0 + timedelta(hours=1)).loss_pct is None


def test_count_readings_includes_those_without_seq(session, node_id):
    service = TelemetryService(session)
    for minute, seq in [(0, 1), (1, None), (2, 3)]:
        service.record_reading(reading(node_id, minute, seq=seq))
    assert service.count_readings(node_id, since=T0 + timedelta(minutes=1)) == 2
    assert service.count_readings(uuid.uuid4(), since=T0) == 0


def test_recent_readings_are_the_latest_in_chronological_order(session, node_id):
    service = TelemetryService(session)
    for minute in range(5):
        service.record_reading(reading(node_id, minute, seq=minute, light_detected=True))
    recent = service.recent_readings(node_id, limit=3)
    assert [r.seq for r in recent.readings] == [2, 3, 4]
    assert recent.interval_s == 60
    assert recent.readings[0].ts == T0 + timedelta(minutes=2)
    assert recent.readings[0].soil_moisture_pct == 38.5


def test_recent_readings_after_a_moment_bring_only_new_ones(session, node_id):
    service = TelemetryService(session)
    for minute in range(4):
        service.record_reading(reading(node_id, minute, seq=minute))
    after = (T0 + timedelta(minutes=2)).replace(tzinfo=None)
    assert [r.seq for r in service.recent_readings(node_id, 60, after).readings] == [3]


def test_history_aggregates_one_variable_and_skips_missing_values(session, node_id):
    service = TelemetryService(session)
    service.record_reading(reading(node_id, 0, seq=0, soil_moisture_pct=Decimal("40.0")))
    service.record_reading(reading(node_id, 30, seq=1, soil_moisture_pct=Decimal("38.0")))
    service.record_reading(reading(node_id, 40, seq=2, soil_moisture_pct=None))
    result = service.history(node_id, "soil_moisture_pct", T0, T0 + timedelta(days=1))
    assert (result.unit, result.interval) == ("%", "1h")
    assert [(p.ts, p.avg, p.min, p.max) for p in result.points] == [(T0, 39.0, 38.0, 40.0)]


def test_history_of_another_node_or_outside_the_range_is_empty(session, node_id):
    service = TelemetryService(session)
    service.record_reading(reading(node_id, 0, seq=0))
    later = service.history(node_id, "air_temperature_c", T0, T0 + timedelta(hours=1))
    assert later.points == [] and later.summary.avg is None


def test_typical_interval_ignores_a_lost_reading_and_a_reboot():
    seconds = [0, 60, 120, 240, 300, 360]
    moments = [T0 + timedelta(seconds=s) for s in seconds]
    assert typical_interval_s(moments) == 60
    assert typical_interval_s([T0, T0]) is None
    assert typical_interval_s([T0]) is None


def at(moment: datetime, seq: int, node_id, **values) -> TelemetryReadingCreate:
    return TelemetryReadingCreate(
        node_id=node_id,
        observed_at=moment,
        received_at=moment,
        seq=seq,
        schema_version="telemetry.v2",
        **values,
    )


def test_hourly_readings_take_the_hour_that_ends_at_each_mark(session, node_id):
    telemetry = TelemetryService(session)
    # 12:00:00 cierra la hora de las 12; 12:00:01 ya es de la hora que termina a las 13.
    for seq, (moment, soil, light) in enumerate(
        [
            (T0, "40.0", True),
            (T0 + timedelta(seconds=1), "30.0", True),
            (T0 + timedelta(minutes=30), "31.0", False),
            (T0 + timedelta(hours=1), "32.0", None),
        ]
    ):
        telemetry.record_reading(
            at(moment, seq, node_id, soil_moisture_pct=Decimal(soil), light_detected=light)
        )
    hours = telemetry.hourly_readings(node_id, T0, T0 + timedelta(hours=2))
    assert [h.hour for h in hours] == [T0 + timedelta(hours=n) for n in range(3)]
    assert [h.readings for h in hours] == [1, 3, 0]
    assert [h.soil_moisture_pct for h in hours] == [40.0, 31.0, None]
    # El mínimo y el máximo dejan ver una sonda que se soltó o se conectó a mitad de hora.
    assert [(h.soil_moisture_min_pct, h.soil_moisture_max_pct) for h in hours] == [
        (40.0, 40.0),
        (30.0, 32.0),
        (None, None),
    ]
    # La lectura sin luz reportada no cuenta: 1 de 2 con luz.
    assert [h.light_detected for h in hours] == [1.0, 0.5, None]
    assert hours[2].air_temperature_c is None


def test_hourly_readings_ignore_other_nodes_and_missing_values(session, node_id):
    telemetry = TelemetryService(session)
    telemetry.record_reading(at(T0, 1, node_id, air_temperature_c=Decimal("20.5")))
    telemetry.record_reading(at(T0 - timedelta(minutes=10), 2, node_id))
    (hour,) = telemetry.hourly_readings(node_id, T0, T0)
    assert (hour.readings, hour.air_temperature_c, hour.soil_moisture_pct) == (2, 20.5, None)
    assert telemetry.hourly_readings(uuid.uuid4(), T0, T0)[0].readings == 0


@pytest.mark.parametrize(
    ("first", "last"),
    [
        (T0 + timedelta(minutes=5), T0 + timedelta(hours=1)),
        (T0 + timedelta(hours=1), T0),
        (T0, T0 + timedelta(days=31, hours=1)),
    ],
)
def test_hourly_readings_need_whole_hours_in_a_bounded_range(session, node_id, first, last):
    with pytest.raises(InvalidRangeError):
        TelemetryService(session).hourly_readings(node_id, first, last)


@pytest.fixture
def author(session, node_id, monkeypatch):
    """Un admin (para que el autor no sea el único y se pueda quitar) y Luis, el autor."""
    monkeypatch.setattr(passwords, "SCRYPT_N", 2**10)
    auth = AuthService(session)
    auth.create_admin(AdminCreate(name="Ana", email="ana@finca.co", password="una frase larga"))
    data = UserCreate(
        name="Luis",
        email="luis@finca.co",
        role="farmer",
        password="temporal-123",
        farm_ids=["finca-uts"],
    )
    return auth.create_user(data)


def ph(node, author, minutes_ago: int = 0, **values) -> ManualReadingCreate:
    return ManualReadingCreate(
        farm_id=values.pop("farm_id", node.farm_id),
        node_id=node.id,
        value=values.pop("value", Decimal("6.2")),
        measured_at=T0 - timedelta(minutes=minutes_ago),
        recorded_by=author.id,
        **values,
    )


def test_manual_readings_are_listed_by_farm_newest_measure_first(session, node_id, author):
    service = TelemetryService(session)
    node = DeviceService(session).get_node(node_id)
    for minutes_ago in (30, 0, 60):
        service.record_manual_reading(ph(node, author, minutes_ago), now=T0)
    listed = service.manual_readings([node.farm_id], "soil_ph", limit=2)
    assert [r.measured_at for r in listed] == [T0, T0 - timedelta(minutes=30)]
    assert listed[0].value == 6.2 and listed[0].recorded_by == author.id
    assert service.manual_readings([uuid.uuid4()], "soil_ph", limit=10) == []
    assert service.manual_readings([], "soil_ph", limit=10) == []
    assert service.manual_readings([node.farm_id], "soil_ph", 10, node_id=uuid.uuid4()) == []


def test_a_manual_reading_cannot_be_taken_in_the_future(session, node_id, author):
    node = DeviceService(session).get_node(node_id)
    with pytest.raises(InvalidManualReadingError):
        TelemetryService(session).record_manual_reading(ph(node, author, minutes_ago=-1), now=T0)


@pytest.mark.parametrize(
    "values", [{"value": Decimal("14.01")}, {"value": Decimal("-0.1")}, {"notes": "x" * 201}]
)
def test_a_manual_reading_keeps_ph_and_notes_in_range(session, node_id, author, values):
    node = DeviceService(session).get_node(node_id)
    with pytest.raises(ValidationError):
        ph(node, author, **values)


def test_blank_notes_are_stored_as_none(session, node_id, author):
    node = DeviceService(session).get_node(node_id)
    saved = TelemetryService(session).record_manual_reading(ph(node, author, notes="  "), T0)
    assert saved.notes is None


def test_a_manual_reading_cannot_tie_a_node_to_another_farm(session, node_id, author):
    node = DeviceService(session).get_node(node_id)
    other = FarmService(session).create_farm(
        FarmCreate(
            mqtt_farm_id="finca-dos",
            name="Finca Dos",
            municipality="Piedecuesta, Santander",
            latitude=Decimal("7.0"),
            longitude=Decimal("-73.0"),
        )
    )
    with pytest.raises(IntegrityError):
        TelemetryService(session).record_manual_reading(ph(node, author, farm_id=other.id), T0)


def test_the_author_of_a_manual_reading_is_disabled_instead_of_deleted(session, node_id, author):
    node = DeviceService(session).get_node(node_id)
    TelemetryService(session).record_manual_reading(ph(node, author), T0)
    assert AuthService(session).remove_user(author.id) == "disabled"


def test_variable_summary_aggregates_the_range_in_the_database(session, node_id):
    service = TelemetryService(session)
    for minute, moisture, light in [(0, "40.0", True), (1, "35.5", False), (2, "30.0", None)]:
        values = {"soil_moisture_pct": Decimal(moisture), "light_detected": light}
        service.record_reading(reading(node_id, minute, seq=minute, **values))
    end = T0 + timedelta(minutes=2)
    soil = service.variable_summary(node_id, "soil_moisture_pct", T0, end)
    assert (soil.avg, soil.min, soil.max) == (35.17, 30.0, 40.0)
    light = service.variable_summary(node_id, "light_detected", T0, end)
    assert (light.avg, light.min, light.max) == (0.5, 0.0, 1.0)
    empty = service.variable_summary(node_id, "air_temperature_c", T0, end)
    assert (empty.avg, empty.min, empty.max) == (None, None, None)
