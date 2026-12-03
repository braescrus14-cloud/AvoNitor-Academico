"""Los mensajes del simulador cumplen `contracts/schemas/` y simulan pérdida y reinicio."""

import argparse
import json
import random
import re
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from avonitor_simulator.main import parse_disconnects
from avonitor_simulator.node import ADC_DRY, ADC_WET, SimulatedNode, soil_adc_from_pct
from avonitor_simulator.serial_bridge import parse_line, status, telemetry

SCHEMAS = Path(__file__).resolve().parents[3] / "contracts" / "schemas"
NOON_LOCAL = datetime(2026, 11, 18, 17, 0, tzinfo=UTC)  # 12:00 en Colombia (UTC-5)
MIDNIGHT_LOCAL = datetime(2026, 11, 18, 5, 0, tzinfo=UTC)

JSON_TYPES = {
    "object": dict,
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
}


def contract_errors(value, schema: dict, path: str = "") -> list[str]:
    """Valida el subconjunto de JSON Schema que usan los contratos, sin `jsonschema`."""
    if "const" in schema and value != schema["const"]:
        return [f"{path}: debe ser {schema['const']!r}"]
    expected = JSON_TYPES.get(schema.get("type", ""))
    is_bool = isinstance(value, bool)
    if expected and (not isinstance(value, expected) or (is_bool and schema["type"] != "boolean")):
        return [f"{path}: no es {schema['type']}"]
    errors = []
    if "minimum" in schema and value < schema["minimum"]:
        errors.append(f"{path}: menor que {schema['minimum']}")
    if "maximum" in schema and value > schema["maximum"]:
        errors.append(f"{path}: mayor que {schema['maximum']}")
    if "pattern" in schema and not re.fullmatch(schema["pattern"].strip("^$"), value):
        errors.append(f"{path}: no cumple {schema['pattern']}")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        errors += [f"{path}.{key}: falta" for key in schema.get("required", []) if key not in value]
        for key, item in value.items():
            if key in properties:
                errors += contract_errors(item, properties[key], f"{path}.{key}")
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}.{key}: no está en el contrato")
            elif isinstance(schema.get("additionalProperties"), dict):
                errors += contract_errors(item, schema["additionalProperties"], f"{path}.{key}")
    return errors


def contract(name: str) -> dict:
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


def node(seed: int = 1) -> SimulatedNode:
    return SimulatedNode("nodo-01", random.Random(seed))


def test_the_contract_checker_catches_errors():
    schema = contract("telemetry.v2.json")
    bad = {"schema": "telemetry.v1", "node_id": "N", "ts": "x", "readings": {"lux": 1}}
    assert len(contract_errors(bad, schema)) == 3


def test_a_day_of_readings_follows_telemetry_v2():
    simulated, schema = node(), contract("telemetry.v2.json")
    for minute in range(0, 24 * 60, 7):
        message = simulated.next_reading(NOON_LOCAL + timedelta(minutes=minute))
        assert contract_errors(message, schema) == []
        assert "illuminance_lux" not in message["readings"]


@pytest.mark.parametrize("online", [True, False])
def test_status_follows_node_status_v1(online):
    simulated = node()
    simulated.started_at = NOON_LOCAL
    message = simulated.status(NOON_LOCAL + timedelta(seconds=30), online)
    assert contract_errors(message, contract("node-status.v1.json")) == []
    assert message.get("uptime_s", 30) == 30


def test_light_follows_the_local_day():
    assert node().next_reading(NOON_LOCAL)["readings"]["light_detected"] is True
    assert node().next_reading(MIDNIGHT_LOCAL)["readings"]["light_detected"] is False


def test_lost_messages_leave_a_gap_in_seq():
    simulated = node()
    sent = [simulated.next_reading(NOON_LOCAL, loss_pct=50) for _ in range(40)]
    received = [m["seq"] for m in sent if m is not None]
    assert simulated.lost and received
    assert sorted(received + simulated.lost) == list(range(40))


def test_soil_adc_matches_the_firmware_calibration():
    assert soil_adc_from_pct(0) == ADC_DRY
    assert soil_adc_from_pct(100) == ADC_WET
    message = node().next_reading(NOON_LOCAL)
    pct = message["readings"]["soil_moisture_pct"]
    assert message["readings"]["soil_adc_raw"] == soil_adc_from_pct(pct)


def test_same_seed_gives_same_messages():
    assert node(7).next_reading(NOON_LOCAL) == node(7).next_reading(NOON_LOCAL)


def test_disconnect_option():
    assert parse_disconnects(["nodo-02:90"]) == {"nodo-02": 90.0}
    with pytest.raises(argparse.ArgumentTypeError, match="nodo:segundos"):
        parse_disconnects(["nodo-02"])


def order(action: str = "start", duration_s: int | None = 300) -> dict:
    message = {"schema": "irrigation-command.v1", "command_id": str(uuid.uuid4()), "action": action}
    if duration_s is not None:
        message["duration_s"] = duration_s
    return message


def assert_contract_ack(ack: dict) -> None:
    assert contract_errors(ack, contract("irrigation-command.v1.json")) == []
    assert ack["status"] in {"accepted", "rejected", "completed"}
    # El `if/then` del contrato, que el validador de arriba no revisa.
    assert ack["action"] != "start" or "duration_s" in ack


def test_an_order_opens_the_valve_until_its_duration_and_wets_the_soil():
    simulated = node()
    start = order(duration_s=120)
    [accepted] = simulated.handle_command(start, NOON_LOCAL)
    assert (accepted["status"], simulated.valve_open) == ("accepted", True)
    assert simulated.status(NOON_LOCAL)["valve_open"] is True
    assert simulated.check_valve(NOON_LOCAL + timedelta(seconds=119)) == []
    before = simulated.soil_moisture_pct
    [completed] = simulated.check_valve(NOON_LOCAL + timedelta(seconds=120))
    assert (completed["command_id"], completed["status"]) == (start["command_id"], "completed")
    assert not simulated.valve_open
    assert simulated.soil_moisture_pct == pytest.approx(before + 4.0)  # 2 min × 2 %/min
    for ack in (accepted, completed):
        assert_contract_ack(ack)


def test_a_second_start_is_rejected_and_a_stop_closes_the_valve():
    simulated = node()
    simulated.handle_command(order(), NOON_LOCAL)
    [busy] = simulated.handle_command(order(), NOON_LOCAL)
    assert (busy["status"], busy["detail"]) == ("rejected", "busy")
    [stopped] = simulated.handle_command(order("stop", None), NOON_LOCAL + timedelta(seconds=30))
    assert (stopped["status"], simulated.valve_open) == ("completed", False)
    # Ya cerrada, la orden vieja no manda un `completed` al cumplir su duración.
    assert simulated.check_valve(NOON_LOCAL + timedelta(hours=1)) == []
    for ack in (busy, stopped):
        assert_contract_ack(ack)


@pytest.mark.parametrize(
    "message",
    [
        {"schema": "otro", "command_id": "x", "action": "stop"},
        order(duration_s=None),
        order(duration_s=3601),
        order(action="open"),
    ],
    ids=["otro-esquema", "sin-duracion", "mas-de-una-hora", "accion-desconocida"],
)
def test_invalid_orders_are_ignored_and_never_open_the_valve(message):
    simulated = node()
    assert simulated.handle_command(message, NOON_LOCAL) == []
    assert not simulated.valve_open


def test_bridge_turns_a_collector_line_into_valid_telemetry():
    line = parse_line("R,9921,49607500,1179,100.0,29.5,69.7,0\r\n")
    message = telemetry("nodo-casa-01", line, NOON_LOCAL)
    schema = json.loads((SCHEMAS / "telemetry.v2.json").read_text(encoding="utf-8"))
    assert contract_errors(message, schema) == []
    assert message["seq"] == 9921
    assert message["readings"] == {
        "soil_adc_raw": 1179,
        "soil_moisture_pct": 100.0,
        "air_temperature_c": 29.5,
        "air_humidity_pct": 69.7,
        "light_detected": False,
    }
    node_status = status(line, NOON_LOCAL)
    status_schema = json.loads((SCHEMAS / "node-status.v1.json").read_text(encoding="utf-8"))
    assert contract_errors(node_status, status_schema) == []
    assert node_status["uptime_s"] == 49607 and node_status["valve_open"] is False


def test_bridge_drops_what_the_sensor_could_not_read():
    # El DHT22 sin respuesta da `nan`: no se envía, y el resto de la lectura sí.
    line = parse_line("R,7,35000,2100,81.4,nan,nan,1")
    assert line.readings == {
        "soil_adc_raw": 2100,
        "soil_moisture_pct": 81.4,
        "light_detected": True,
    }


@pytest.mark.parametrize(
    "text",
    ["# avonitor-collector firmware=1.5", "R,1,2,3", "R,x,2,3,4,5,6,7", "", "R,-1,2,3,4,5,6,0"],
)
def test_bridge_ignores_comments_and_broken_lines(text):
    assert parse_line(text) is None
