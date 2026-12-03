"""Exportación de datasets en CSV (RF-22, `datos-api.md`, «Datasets»).

Solo de los nodos de las fincas que ve el usuario. Qué lleva cada fila lo decide el core
(`IrrigationService.dataset`); aquí solo se escribe el CSV con los identificadores públicos.
"""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status

from avonitor_api.csv_export import csv_download, csv_text
from avonitor_api.deps import CurrentUser, SessionDep
from avonitor_api.openapi import errors
from avonitor_api.routers.telemetry import PublicId, visible_node
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.irrigation.dataset import DATASET_COLUMNS, DatasetRow
from avonitor_core.domains.irrigation.service import InvalidRangeError, IrrigationService

router = APIRouter(prefix="/datasets", tags=["datasets"])


def dataset_csv(farm_id: str, node_id: str, rows: list[DatasetRow]) -> str:
    """El CSV con `farm_id` y `node_id` delante de `DATASET_COLUMNS`."""
    return csv_text(
        ("farm_id", "node_id", *DATASET_COLUMNS),
        (
            (farm_id, node_id, *(values[column] for column in DATASET_COLUMNS))
            for values in (row.model_dump() for row in rows)
        ),
    )


@router.get(
    "/irrigation",
    summary="Dataset horario de un nodo en CSV",
    responses=errors(400, 401, 403, 404) | {200: {"content": {"text/csv": {}}}},
    response_class=Response,
)
def irrigation_dataset(
    user: CurrentUser,
    session: SessionDep,
    start: Annotated[datetime, Query(alias="from")],
    end: Annotated[datetime, Query(alias="to")],
    node_id: PublicId = None,
    farm_id: PublicId = None,
) -> Response:
    """Una fila por hora en punto UTC de `from` a `to` (incluidas, hasta 31 días): lecturas,
    clima y riego con las columnas que usa `ml/`. 400 si las horas no son en punto o el rango
    no cabe; 404 si el nodo no es de una finca que el usuario ve."""
    node = visible_node(session, user, node_id, farm_id)
    try:
        rows = IrrigationService(session).dataset(node.id, start, end)
    except InvalidRangeError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    farm_ids = {farm.id: farm.mqtt_farm_id for farm in FarmService(session).list_farms()}
    public_farm_id = farm_ids[node.farm_id]
    name = f"avonitor-{public_farm_id}-{node.mqtt_node_id}-{start:%Y%m%d%H}-{end:%Y%m%d%H}.csv"
    return csv_download(dataset_csv(public_farm_id, node.mqtt_node_id, rows), name)
