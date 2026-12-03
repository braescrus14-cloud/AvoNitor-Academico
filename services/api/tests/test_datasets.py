import csv
import io
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from avonitor_core.domains.devices.schemas import NodeCreate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import PlotCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.irrigation.dataset import DATASET_COLUMNS
from avonitor_core.domains.telemetry.schemas import TelemetryReadingCreate
from avonitor_core.domains.telemetry.service import TelemetryService

DATASET = "/api/v1/datasets/irrigation"
T0 = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)


@pytest.fixture
def nodes(db, world):
    """`nodo-01` en `finca-uts`, con dos lecturas a las 12:30, y `nodo-09` en `finca-dos`."""
    with db() as session:
        farms, devices = FarmService(session), DeviceService(session)
        registered = {}
        for farm_id, node_id in (("finca-uts", "nodo-01"), ("finca-dos", "nodo-09")):
            farm = farms.get_farm(farm_id)
            plot = farms.add_plot(farm_id, PlotCreate(name="Lote"))
            registered[node_id] = devices.register_node(
                NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id=node_id, name="N")
            )
        telemetry = TelemetryService(session)
        for seq, moisture in enumerate(("40.0", "38.0")):
            moment = T0 + timedelta(minutes=30 + seq)
            telemetry.record_reading(
                TelemetryReadingCreate(
                    node_id=registered["nodo-01"].id,
                    observed_at=moment,
                    received_at=moment,
                    seq=seq,
                    schema_version="telemetry.v2",
                    soil_moisture_pct=Decimal(moisture),
                )
            )


def params(**overrides) -> dict:
    return {
        "node_id": "nodo-01",
        "from": "2026-11-18T12:00:00Z",
        "to": "2026-11-18T14:00:00Z",
    } | overrides


def test_the_dataset_needs_a_session(client, nodes):
    assert client.get(DATASET, params=params()).status_code == 401


def test_farmer_downloads_the_csv_of_own_node(client, nodes, login):
    response = client.get(DATASET, params=params(), headers=login("luis@finca.co"))
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert response.headers["content-disposition"] == (
        'attachment; filename="avonitor-finca-uts-nodo-01-2026111812-2026111814.csv"'
    )
    rows = list(csv.DictReader(io.StringIO(response.text)))
    assert list(rows[0]) == ["farm_id", "node_id", *DATASET_COLUMNS]
    assert [row["hour"] for row in rows] == [
        "2026-11-18T12:00:00Z",
        "2026-11-18T13:00:00Z",
        "2026-11-18T14:00:00Z",
    ]
    empty, measured = rows[0], rows[1]
    assert (measured["farm_id"], measured["node_id"]) == ("finca-uts", "nodo-01")
    assert (measured["readings"], measured["soil_moisture_pct"]) == ("2", "39.0")
    # Lo que no llegó queda vacío, nunca en cero; los sí/no van como 1/0.
    assert (empty["readings"], empty["soil_moisture_pct"], empty["precipitation_mm"]) == (
        "0",
        "",
        "",
    )
    assert (empty["weather_missing"], empty["irrigated"], empty["irrigated_s"]) == ("1", "0", "0")


def test_a_node_of_another_farm_is_not_revealed(client, nodes, login):
    farmer = login("luis@finca.co")
    assert client.get(DATASET, params=params(node_id="nodo-09"), headers=farmer).status_code == 404
    admin = login("ana@finca.co")
    assert client.get(DATASET, params=params(node_id="nodo-09"), headers=admin).status_code == 200


@pytest.mark.parametrize(
    "overrides",
    [
        {"from": "2026-11-18T12:30:00Z"},
        {"from": "2026-11-18T15:00:00Z"},
        {"from": "2026-10-18T13:00:00Z"},
        {"node_id": None},
    ],
)
def test_bad_ranges_and_a_missing_node_are_rejected(client, nodes, login, overrides):
    query = {key: value for key, value in params(**overrides).items() if value is not None}
    response = client.get(DATASET, params=query, headers=login("luis@finca.co"))
    assert response.status_code == 400
