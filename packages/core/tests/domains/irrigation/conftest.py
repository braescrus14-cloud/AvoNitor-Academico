"""Nodos y usuario de prueba para el dominio irrigation."""

from decimal import Decimal

import pytest

from avonitor_core.domains.auth import passwords
from avonitor_core.domains.auth.schemas import AdminCreate
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.schemas import NodeCreate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import FarmCreate, PlotCreate
from avonitor_core.domains.farms.service import FarmService


def _register_nodes(session, *mqtt_node_ids: str):
    farms = FarmService(session)
    farm = farms.create_farm(
        FarmCreate(
            mqtt_farm_id="finca-uts",
            name="Finca UTS",
            municipality="Bucaramanga, Santander",
            latitude=Decimal("7.1193"),
            longitude=Decimal("-73.1227"),
        )
    )
    plot = farms.add_plot("finca-uts", PlotCreate(name="Lote 1"))
    devices = DeviceService(session)
    return [
        devices.register_node(
            NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id=mqtt_id, name=mqtt_id)
        )
        for mqtt_id in mqtt_node_ids
    ]


@pytest.fixture
def nodes(session):
    """Dos nodos de la misma finca: `nodo-01` y `nodo-02`."""
    return _register_nodes(session, "nodo-01", "nodo-02")


@pytest.fixture
def node(nodes):
    return nodes[0]


@pytest.fixture
def user(session, monkeypatch):
    # El costo real de scrypt tarda unas décimas por hash; aquí no importa.
    monkeypatch.setattr(passwords, "SCRYPT_N", 2**10)
    data = AdminCreate(name="Ana Pérez", email="ana@finca.co", password="una frase larga")
    return AuthService(session).create_admin(data)
