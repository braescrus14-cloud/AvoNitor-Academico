from contextlib import nullcontext
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from pydantic import SecretStr

from avonitor_core import farm_setup
from avonitor_core.domains.alerts.defaults import DEFAULT_RULES
from avonitor_core.domains.alerts.service import AlertService
from avonitor_core.domains.auth import passwords
from avonitor_core.domains.auth.schemas import AdminCreate, UserCreate
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import PlotUpdate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.telemetry.models import ManualReading

NOW = datetime(2026, 11, 20, 2, 0, tzinfo=UTC)
CREATE = [
    "create",
    "finca-uts",
    "--name",
    "Finca UTS",
    "--municipality",
    "Piedecuesta, Santander",
    "--latitude",
    "7.0811",
    "--longitude",
    "-73.0498",
]


@pytest.fixture
def setup_session(session, monkeypatch):
    monkeypatch.setattr(farm_setup, "SessionLocal", lambda: nullcontext(session))
    return session


def test_a_new_farm_gets_its_default_alert_rules(setup_session, capsys):
    assert farm_setup.main(CREATE) == 0
    farm = FarmService(setup_session).get_farm("finca-uts")
    assert len(AlertService(setup_session).rules_of_farm(farm.id)) == len(DEFAULT_RULES)
    assert "Finca creada: finca-uts" in capsys.readouterr().out


def test_a_repeated_farm_exits_with_an_error(setup_session, capsys):
    assert farm_setup.main(CREATE) == 0
    assert farm_setup.main(CREATE) == 1
    assert "Ya existe la finca" in capsys.readouterr().err


def test_an_invalid_farm_id_is_explained_without_a_traceback(setup_session, capsys):
    # Con mayúsculas no coincidiría con el tópico MQTT que publica el nodo.
    assert farm_setup.main([*CREATE[:1], "Finca UTS", *CREATE[2:]]) == 1
    assert "mqtt_farm_id" in capsys.readouterr().err


def test_plot_and_node_are_registered_where_the_topic_expects(setup_session, capsys):
    farm_setup.main(CREATE)
    assert farm_setup.main(["add-plot", "finca-uts", "Lote norte", "--variety", "Hass"]) == 0
    assert (
        farm_setup.main(["add-node", "finca-uts", "Lote norte", "nodo-lab-01", "--name", "Nodo 01"])
        == 0
    )
    [node] = DeviceService(setup_session).list_nodes("finca-uts")
    assert node.mqtt_node_id == "nodo-lab-01"
    # El modelo de riego lee la variedad del lote del nodo.
    assert DeviceService(setup_session).node_variety(node.id) == "Hass"
    assert farm_setup.main(["list"]) == 0
    assert "nodo-lab-01 (Nodo 01)" in capsys.readouterr().out


def test_a_node_in_a_missing_plot_is_rejected(setup_session, capsys):
    farm_setup.main(CREATE)
    assert farm_setup.main(["add-node", "finca-uts", "Lote x", "nodo-01", "--name", "N"]) == 1
    assert "no tiene el lote" in capsys.readouterr().err


def test_assign_gives_a_farmer_one_more_farm(setup_session):
    farm_setup.main(CREATE)
    farm_setup.main(["create", "finca-dos", *CREATE[2:]])
    auth = AuthService(setup_session)
    # El alta desde Usuarios ya trae su primera finca (P-29); `assign` le suma otra.
    user = auth.create_user(
        UserCreate(
            name="Luis",
            email="luis@finca.co",
            role="farmer",
            password=SecretStr("temporal-123"),
            farm_ids=["finca-dos"],
        )
    )
    assert [farm.mqtt_farm_id for farm in auth.visible_farms(user)] == ["finca-dos"]
    assert farm_setup.main(["assign", "luis@finca.co", "finca-uts"]) == 0
    assert sorted(farm.mqtt_farm_id for farm in auth.visible_farms(user)) == [
        "finca-dos",
        "finca-uts",
    ]


def test_assigning_an_unknown_user_exits_with_an_error(setup_session, capsys):
    farm_setup.main(CREATE)
    assert farm_setup.main(["assign", "nadie@finca.co", "finca-uts"]) == 1
    assert "No existe un usuario" in capsys.readouterr().err


def test_edit_plot_registers_a_new_variety_as_a_replanting(setup_session):
    farm_setup.main(CREATE)
    farm_setup.main(["add-plot", "finca-uts", "Lote norte", "--variety", "Hass"])
    plot, variety = farm_setup.edit_plot(
        setup_session, "finca-uts", "Lote norte", PlotUpdate(name="Lote alto"), NOW, "Lorena"
    )
    assert (plot.name, variety) == ("Lote alto", "Lorena")
    # El cultivo anterior queda en el historial; la misma variedad no crea otro.
    farm_setup.edit_plot(setup_session, "finca-uts", "Lote alto", PlotUpdate(), NOW, "Lorena")
    crops = FarmService(setup_session).list_crops(plot.id)
    assert sorted(crop.variety for crop in crops) == ["Hass", "Lorena"]
    # Sembrado el día de la finca (UTC−5): a las 02:00 UTC todavía es el día anterior.
    [replanted] = [crop for crop in crops if crop.variety == "Lorena"]
    assert replanted.planted_at == date(2026, 11, 19)


def test_a_plot_with_nodes_is_not_removed(setup_session):
    farm_setup.main(CREATE)
    farm_setup.main(["add-plot", "finca-uts", "Lote norte"])
    farm_setup.main(["add-node", "finca-uts", "Lote norte", "nodo-01", "--name", "Nodo 01"])
    with pytest.raises(farm_setup.PlotInUseError, match="nodo-01"):
        farm_setup.remove_plot(setup_session, "finca-uts", "Lote norte")
    assert [p.name for p in FarmService(setup_session).list_plots("finca-uts")] == ["Lote norte"]


def test_a_plot_cited_by_a_ph_reading_is_not_removed(setup_session, monkeypatch):
    # El pH se puede anotar por lote (`manual_readings.plot_id`): borrar el lote rompería ese
    # historial, igual que el de un nodo.
    monkeypatch.setattr(passwords, "SCRYPT_N", 2**10)
    admin = AuthService(setup_session).create_admin(
        AdminCreate(name="Ana Pérez", email="ana@finca.co", password="una frase larga")
    )
    farm_setup.main(CREATE)
    farm_setup.main(["add-plot", "finca-uts", "Lote norte"])
    farm = FarmService(setup_session).get_farm("finca-uts")
    plot = FarmService(setup_session).get_plot("finca-uts", "Lote norte")
    setup_session.add(
        ManualReading(
            farm_id=farm.id,
            plot_id=plot.id,
            value=Decimal("6.2"),
            measured_at=datetime(2026, 11, 20, 9, tzinfo=UTC),
            recorded_by=admin.id,
        )
    )
    setup_session.commit()
    with pytest.raises(farm_setup.PlotInUseError, match="pH"):
        farm_setup.remove_plot(setup_session, "finca-uts", "Lote norte")


def test_an_empty_plot_is_removed(setup_session):
    farm_setup.main(CREATE)
    farm_setup.main(["add-plot", "finca-uts", "Lote norte", "--variety", "Hass"])
    farm_setup.main(["add-plot", "finca-uts", "Lote sur"])
    farm_setup.remove_plot(setup_session, "finca-uts", "Lote norte")
    assert [p.name for p in FarmService(setup_session).list_plots("finca-uts")] == ["Lote sur"]
