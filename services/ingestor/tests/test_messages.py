"""Los modelos de `messages.py` no se pueden separar de `contracts/schemas/`."""

import json
from pathlib import Path

import pytest

from avonitor_ingestor.messages import (
    IrrigationCommandV1,
    NodeStatusV1,
    TelemetryReadings,
    TelemetryV2,
)

SCHEMAS = Path(__file__).resolve().parents[3] / "contracts" / "schemas"


def contract(name: str) -> dict:
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


def bounds(properties: dict) -> dict[str, tuple]:
    return {
        name: (spec.get("minimum"), spec.get("maximum"))
        for name, spec in properties.items()
        if "minimum" in spec or "maximum" in spec
    }


def model_bounds(model) -> dict[str, tuple]:
    properties = model.model_json_schema(by_alias=True)["properties"]
    found = {}
    for name, spec in properties.items():
        options = spec.get("anyOf", [spec])
        limits = [(o.get("minimum"), o.get("maximum")) for o in options if "type" in o]
        limits = [pair for pair in limits if pair != (None, None)]
        if limits:
            found[name] = limits[0]
    return found


@pytest.mark.parametrize(
    ("model", "schema_file"),
    [
        (TelemetryV2, "telemetry.v2.json"),
        (NodeStatusV1, "node-status.v1.json"),
        (IrrigationCommandV1, "irrigation-command.v1.json"),
    ],
)
def test_same_fields_and_required_fields_as_the_contract(model, schema_file):
    schema = contract(schema_file)
    generated = model.model_json_schema(by_alias=True)
    assert set(generated["properties"]) == set(schema["properties"])
    assert set(generated.get("required", [])) == set(schema["required"])


def test_same_ranges_as_the_contract():
    schema = contract("telemetry.v2.json")
    assert model_bounds(TelemetryReadings) == bounds(schema["properties"]["readings"]["properties"])
    assert model_bounds(TelemetryV2) == bounds(schema["properties"])
    command = contract("irrigation-command.v1.json")
    assert model_bounds(IrrigationCommandV1) == bounds(command["properties"])


def test_readings_accept_integers_for_decimal_values():
    # Un nodo puede mandar 38 en vez de 38.0: el contrato lo llama `number`.
    assert (
        TelemetryReadings.model_validate_json('{"soil_moisture_pct": 38}').soil_moisture_pct == 38
    )
