import csv
import io
import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from avonitor_core.domains.devices.schemas import NodeCreate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import PlotCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.telemetry.schemas import TelemetryReadingCreate
from avonitor_core.domains.telemetry.service import TelemetryService

REPORTS = "/api/v1/reports"
T0 = datetime(2026, 11, 12, 12, 0, tzinfo=UTC)


@pytest.fixture
def nodes(db, world):
    """`nodo-01` en las dos fincas (con una lectura en `finca-uts`) y `nodo-09` en finca-dos."""
    with db() as session:
        farms, devices = FarmService(session), DeviceService(session)
        for farm_id, node_ids in (
            ("finca-uts", ["nodo-01"]),
            ("finca-dos", ["nodo-01", "nodo-09"]),
        ):
            farm = farms.get_farm(farm_id)
            plot = farms.add_plot(farm_id, PlotCreate(name="Lote"))
            for node_id in node_ids:
                node = devices.register_node(
                    NodeCreate(
                        farm_id=farm.id, plot_id=plot.id, mqtt_node_id=node_id, name=f"N {node_id}"
                    )
                )
                if farm_id == "finca-uts":
                    TelemetryService(session).record_reading(
                        TelemetryReadingCreate(
                            node_id=node.id,
                            observed_at=T0,
                            received_at=T0,
                            schema_version="telemetry.v2",
                            soil_moisture_pct=Decimal("39.9"),
                        )
                    )


def week(**fields) -> dict:
    body = {
        "title": "Semana 46",
        "from": "2026-11-09T00:00:00Z",
        "to": "2026-11-15T23:59:59Z",
        "node_ids": ["nodo-01"],
    }
    return body | fields


def test_reports_need_a_session(client, nodes):
    assert client.get(REPORTS).status_code == 401
    assert client.post(REPORTS, json=week()).status_code == 401
    assert client.get(f"{REPORTS}/{uuid.uuid4()}").status_code == 401
    assert client.get(f"{REPORTS}/{uuid.uuid4()}/csv").status_code == 401


def test_farmer_generates_lists_and_reads_a_report_of_own_nodes(client, nodes, login):
    headers = login("luis@finca.co")
    created = client.post(REPORTS, json=week(), headers=headers)
    assert created.status_code == 201, created.text
    report = created.json()
    assert (report["title"], report["status"], report["created_by"]) == (
        "Semana 46",
        "ready",
        "Luis",
    )
    assert (report["from"], report["node_ids"]) == ("2026-11-09T00:00:00Z", ["nodo-01"])
    [node] = report["summary"]["nodes"]
    assert (node["node_id"], node["name"]) == ("nodo-01", "N nodo-01")
    assert node["variables"]["soil_moisture_pct"] == {"avg": 39.9, "min": 39.9, "max": 39.9}
    assert report["summary"]["irrigation"] == {"count": 0, "completed": 0, "water_l": 0.0}
    assert report["summary"]["analysis"] == {"runs": 0, "recommended": 0}
    listed = client.get(REPORTS, headers=headers).json()
    assert [r["id"] for r in listed] == [report["id"]] and "summary" not in listed[0]
    detail = client.get(f"{REPORTS}/{report['id']}", headers=headers)
    assert detail.status_code == 200 and detail.json() == report


def test_a_report_downloads_as_csv(client, nodes, login):
    # RF-10: una fila por variable de cada nodo y los totales del periodo al final. El título
    # lo escribe una persona: las comillas y los espacios no rompen el nombre del archivo.
    headers = login("luis@finca.co")
    report = client.post(REPORTS, json=week(title='Semana "46"'), headers=headers).json()
    response = client.get(f"{REPORTS}/{report['id']}/csv", headers=headers)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert response.headers["content-disposition"] == (
        'attachment; filename="avonitor-reporte-Semana-46-20261109-20261115.csv"'
    )
    rows = list(csv.DictReader(io.StringIO(response.text)))
    by_metric = {(row["metric"], row["node_id"]): row for row in rows}
    soil = by_metric["soil_moisture_pct", "nodo-01"]
    assert (soil["node_name"], soil["avg"], soil["min"], soil["max"]) == (
        "N nodo-01",
        "39.9",
        "39.9",
        "39.9",
    )
    # Sin lecturas de esa variable, vacío: nunca un cero inventado.
    assert by_metric["air_temperature_c", "nodo-01"]["avg"] == ""
    assert [row["metric"] for row in rows[-6:]] == [
        "irrigation_count",
        "irrigation_completed",
        "water_l",
        "analysis_runs",
        "analysis_recommended",
        "alerts",
    ]
    assert by_metric["irrigation_count", ""]["value"] == "0"


def test_farmer_cannot_see_or_generate_reports_of_another_farm(client, nodes, login):
    admin = login("ana@finca.co")
    other = client.post(REPORTS, json=week(node_ids=["nodo-09"]), headers=admin).json()
    farmer = login("luis@finca.co")
    assert client.get(REPORTS, headers=farmer).json() == []
    assert client.get(f"{REPORTS}/{other['id']}", headers=farmer).status_code == 404
    assert client.get(f"{REPORTS}/{other['id']}/csv", headers=farmer).status_code == 404
    assert client.get(f"{REPORTS}/{uuid.uuid4()}", headers=farmer).status_code == 404
    assert client.post(REPORTS, json=week(node_ids=["nodo-09"]), headers=farmer).status_code == 404
    [seen] = client.get(REPORTS, headers=admin).json()
    assert seen["id"] == other["id"]


def test_admin_picks_the_farm_of_a_repeated_node_id(client, nodes, login):
    admin = login("ana@finca.co")
    assert client.post(REPORTS, json=week(), headers=admin).status_code == 400
    chosen = client.post(REPORTS, json=week(), params={"farm_id": "finca-dos"}, headers=admin)
    assert chosen.status_code == 201
    # nodo-01 de finca-dos no tiene lecturas.
    [node] = chosen.json()["summary"]["nodes"]
    assert node["variables"]["soil_moisture_pct"]["avg"] is None


@pytest.mark.parametrize(
    ("fields", "reason"),
    [
        ({"to": "2026-11-09T00:00:00Z"}, "La fecha inicial debe ser anterior a la final"),
        ({"to": "2027-03-01T00:00:00Z"}, "El reporte no puede pasar de 90 días"),
        ({"node_ids": []}, "Nodos: no puede estar vacío"),
        ({"title": ""}, "Título: no puede estar vacío"),
        ({"title": "x" * 151}, "Título: puede tener máximo 150 caracteres"),
        ({"farm_id": "finca-uts"}, "farm_id: no se esperaba este campo"),
    ],
)
def test_report_rejects_an_invalid_request(client, nodes, login, fields, reason):
    response = client.post(REPORTS, json=week(**fields), headers=login("luis@finca.co"))
    assert response.status_code == 422
    assert all("input" not in error for error in response.json()["detail"])
    assert [error["msg"] for error in response.json()["detail"]] == [reason]
