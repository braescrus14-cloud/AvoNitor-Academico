"""Lo que comparten las pruebas del dominio telemetry: una finca con un nodo."""

from decimal import Decimal

import pytest

from avonitor_core.domains.devices.schemas import NodeCreate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import FarmCreate, PlotCreate
from avonitor_core.domains.farms.service import FarmService


@pytest.fixture
def node_id(session):
    farms = FarmService(session)
    farm = farms.create_farm(
        FarmCreate(
            mqtt_farm_id="finca-uts",
            name="Finca UTS",
            municipality="Bucaramanga, Santander",
            latitude=Decimal("7.1"),
            longitude=Decimal("-73.1"),
        )
    )
    plot = farms.add_plot("finca-uts", PlotCreate(name="Lote 1"))
    node = DeviceService(session).register_node(
        NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id="nodo-01", name="Nodo 1")
    )
    return node.id
