"""Base SQLite en memoria con una finca y un nodo registrados (`finca-uts`/`nodo-01`)."""

from collections.abc import Callable
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import avonitor_core.models  # noqa: F401  Registra todas las tablas en Base.metadata.
from avonitor_core.db import Base
from avonitor_core.domains.devices.schemas import NodeCreate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import FarmCreate, PlotCreate
from avonitor_core.domains.farms.service import FarmService


@pytest.fixture
def session_factory() -> Callable[[], Session]:
    # StaticPool: todas las sesiones ven la misma base en memoria. Sin check_same_thread
    # para poder usarla desde el hilo en que main.py corre el guardado.
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record) -> None:
        connection.execute("PRAGMA foreign_keys = ON")

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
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
        DeviceService(session).register_node(
            NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id="nodo-01", name="Nodo 1")
        )
    yield factory
    engine.dispose()
