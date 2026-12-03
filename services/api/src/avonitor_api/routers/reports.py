"""Reportes de un periodo: generarlos, listarlos y ver su resumen (`datos-api.md`, «Reportes»).

Un usuario ve un reporte solo si ve todos sus nodos. El resumen lo arma el core
(`ReportService`); aquí se traducen los nodos y los autores a lo que muestra la web.
"""

import uuid
from collections.abc import Sequence
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response, status
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.orm import Session

from avonitor_api.csv_export import csv_download, csv_text
from avonitor_api.deps import CurrentUser, SessionDep
from avonitor_api.openapi import errors
from avonitor_api.routers.telemetry import PublicId, visible_node
from avonitor_core.domains.auth.schemas import UserRead
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.schemas import NodeRead
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.irrigation.schemas import AnalysisTotals, CommandTotals
from avonitor_core.domains.reports.schemas import ReportCreate, ReportRead, ReportStatus
from avonitor_core.domains.reports.service import ReportNotFoundError, ReportService
from avonitor_core.domains.telemetry.schemas import HistorySummary

router = APIRouter(prefix="/reports", tags=["reports"])


class ReportRequest(BaseModel):
    """Lo que pide la web. El periodo y los nodos los valida el core (`ReportCreate`)."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    title: str
    start: datetime = Field(alias="from")
    end: datetime = Field(alias="to")
    node_ids: list[Annotated[str, Field(max_length=40)]]


class ReportResponse(BaseModel):
    """Un reporte de la lista, con los nodos públicos y el nombre de quien lo pidió."""

    model_config = ConfigDict(populate_by_name=True)

    id: uuid.UUID
    title: str
    start: datetime = Field(alias="from")
    end: datetime = Field(alias="to")
    node_ids: list[str]
    created_at: datetime
    created_by: str | None
    status: ReportStatus


class NodeSummaryResponse(BaseModel):
    node_id: str
    name: str
    variables: dict[str, HistorySummary]


class SummaryResponse(BaseModel):
    nodes: list[NodeSummaryResponse]
    irrigation: CommandTotals
    analysis: AnalysisTotals
    alerts: int


class ReportDetailResponse(ReportResponse):
    """El reporte con su resumen; `summary` es `None` mientras se genera."""

    summary: SummaryResponse | None


def visible_node_ids(session: Session, user: UserRead) -> list[uuid.UUID]:
    """Todos los nodos de las fincas que ve el usuario, también los desactivados: un reporte
    viejo sigue siendo suyo aunque un nodo se haya retirado."""
    devices = DeviceService(session)
    farms = AuthService(session).visible_farms(user)
    return [node.id for farm in farms for node in devices.list_nodes(farm.mqtt_farm_id)]


def report_responses(session: Session, items: Sequence[ReportRead]) -> list[ReportDetailResponse]:
    """Los reportes con los nodos y los autores traducidos. La lista los responde sin
    `summary`: su `response_model` lo deja fuera."""
    devices = DeviceService(session)
    nodes: dict[uuid.UUID, NodeRead] = {}
    for node_id in {node_id for item in items for node_id in item.node_ids}:
        nodes[node_id] = devices.get_node(node_id)
    names = AuthService(session).user_names(item.created_by for item in items)
    responses = []
    for item in items:
        summary = None
        if item.summary is not None:
            summary = SummaryResponse(
                **item.summary.model_dump(exclude={"nodes"}),
                nodes=[
                    NodeSummaryResponse(
                        node_id=nodes[node.node_id].mqtt_node_id,
                        name=nodes[node.node_id].name,
                        variables=node.variables,
                    )
                    for node in item.summary.nodes
                ],
            )
        responses.append(
            ReportDetailResponse(
                id=item.id,
                title=item.title,
                start=item.from_at,
                end=item.to_at,
                node_ids=[nodes[node_id].mqtt_node_id for node_id in item.node_ids],
                created_at=item.created_at,
                created_by=names.get(item.created_by),
                status=item.status,
                summary=summary,
            )
        )
    return responses


@router.get(
    "",
    response_model=list[ReportResponse],
    summary="Reportes generados",
    responses=errors(401, 403),
)
def list_reports(user: CurrentUser, session: SessionDep) -> list[ReportResponse]:
    """Los reportes cuyos nodos ve todos el usuario, del más reciente al más viejo."""
    items = ReportService(session).reports_for(visible_node_ids(session, user))
    return report_responses(session, items)


@router.post(
    "",
    response_model=ReportDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generar un reporte",
    responses=errors(400, 401, 403, 404),
)
def create_report(
    body: ReportRequest, user: CurrentUser, session: SessionDep, farm_id: PublicId = None
) -> ReportDetailResponse:
    """Genera el reporte con su resumen y lo devuelve listo (`ready`).

    Cada nodo se busca en las fincas que ve el usuario: 404 si no existe o es ajeno, 400 si se
    repite en varias fincas y falta `farm_id`. 422 si `from >= to`, el periodo pasa de 90
    días, no hay nodos o el título está vacío o pasa de 150 caracteres.
    """
    nodes = [visible_node(session, user, node_id, farm_id) for node_id in body.node_ids]
    try:
        data = ReportCreate(
            title=body.title,
            from_at=body.start,
            to_at=body.end,
            node_ids=[node.id for node in nodes],
            created_by=user.id,
        )
    except ValidationError as error:
        # El 422 de siempre (`errors.py`), sin el valor enviado. Con `ctx`, para que el motivo
        # en español diga el límite (por ejemplo, el largo máximo del título).
        raise RequestValidationError(error.errors(include_url=False)) from error
    report = ReportService(session).create_report(data)
    return report_responses(session, [report])[0]


@router.get(
    "/{report_id}",
    response_model=ReportDetailResponse,
    summary="Un reporte con su resumen",
    responses=errors(401, 403, 404),
)
def get_report(
    report_id: Annotated[uuid.UUID, Path()], user: CurrentUser, session: SessionDep
) -> ReportDetailResponse:
    """404 si no existe o si incluye un nodo de una finca que el usuario no ve."""
    try:
        report = ReportService(session).get_report(report_id, visible_node_ids(session, user))
    except ReportNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    return report_responses(session, [report])[0]


# Columnas de la descarga. Cada variable de cada nodo es una fila con su promedio, mínimo y
# máximo; los totales del periodo (riego, análisis y alertas) van al final con `value`.
REPORT_CSV_HEADER = ("metric", "node_id", "node_name", "avg", "min", "max", "value")


def report_csv(summary: SummaryResponse) -> str:
    """El resumen del reporte como una tabla larga, fácil de filtrar en una hoja de cálculo."""
    rows: list[tuple[object, ...]] = [
        (variable, node.node_id, node.name, stats.avg, stats.min, stats.max, None)
        for node in summary.nodes
        for variable, stats in node.variables.items()
    ]
    totals = {
        "irrigation_count": summary.irrigation.count,
        "irrigation_completed": summary.irrigation.completed,
        "water_l": summary.irrigation.water_l,
        "analysis_runs": summary.analysis.runs,
        "analysis_recommended": summary.analysis.recommended,
        "alerts": summary.alerts,
    }
    rows += [(metric, None, None, None, None, None, value) for metric, value in totals.items()]
    return csv_text(REPORT_CSV_HEADER, rows)


@router.get(
    "/{report_id}/csv",
    summary="Descargar un reporte en CSV",
    responses=errors(401, 403, 404, 409) | {200: {"content": {"text/csv": {}}}},
    response_class=Response,
)
def download_report(
    report_id: Annotated[uuid.UUID, Path()], user: CurrentUser, session: SessionDep
) -> Response:
    """El resumen del reporte en CSV (RF-10). 404 como `GET /reports/{report_id}`; 409 si
    todavía se está generando."""
    report = get_report(report_id, user, session)
    if report.summary is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "El reporte todavía se está generando")
    name = f"avonitor-reporte-{report.title}-{report.start:%Y%m%d}-{report.end:%Y%m%d}.csv"
    return csv_download(report_csv(report.summary), name)
