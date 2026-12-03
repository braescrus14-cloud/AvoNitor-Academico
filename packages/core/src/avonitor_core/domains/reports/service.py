"""Casos de uso de los reportes. Los datos del periodo los pide a cada dominio por su servicio
(`dominios.md`: reports → telemetry, irrigation, alerts)."""

import uuid
from collections.abc import Collection, Sequence
from datetime import datetime
from typing import get_args

from sqlalchemy.orm import Session

from avonitor_core.domains.alerts.service import AlertService
from avonitor_core.domains.irrigation.service import IrrigationService
from avonitor_core.domains.telemetry.schemas import TelemetryVariable
from avonitor_core.domains.telemetry.service import TelemetryService

from .models import Report
from .repository import ReportRepository
from .schemas import NodeSummary, ReportCreate, ReportRead, ReportSummary

# Las variables de `telemetry.v2` que resume cada nodo; el pH (manual) no entra todavía.
REPORT_VARIABLES: tuple[TelemetryVariable, ...] = get_args(TelemetryVariable)


class ReportNotFoundError(LookupError):
    """No existe el reporte, o incluye un nodo que quien pregunta no ve."""


class ReportService:
    """Única puerta de entrada al dominio reports."""

    def __init__(self, session: Session) -> None:
        self.repository = ReportRepository(session)
        self.telemetry = TelemetryService(session)
        self.irrigation = IrrigationService(session)
        self.alerts = AlertService(session)

    def create_report(self, data: ReportCreate) -> ReportRead:
        """Arma el resumen del periodo y guarda el reporte `ready`, en la misma petición.

        Quien llama ya revisó que la persona ve todos los nodos. El resumen queda guardado:
        el reporte no cambia aunque después lleguen datos del periodo.
        """
        summary = self.summarize(data.node_ids, data.from_at, data.to_at)
        report = Report(
            created_by=data.created_by,
            title=data.title,
            from_at=data.from_at,
            to_at=data.to_at,
            status="ready",
            summary=summary.model_dump(mode="json"),
        )
        self.repository.add(report, data.node_ids)
        return _read(report, data.node_ids)

    def reports_for(self, visible_node_ids: Collection[uuid.UUID]) -> list[ReportRead]:
        """Reportes cuyos nodos ve todos quien pregunta, del más reciente al más viejo.

        Un reporte con un nodo de una finca ajena no aparece, aunque los demás sean suyos.
        """
        visible = set(visible_node_ids)
        reports = self.repository.newest_first()
        nodes = self.repository.nodes_of([report.id for report in reports])
        return [_read(r, nodes[r.id]) for r in reports if nodes[r.id] <= visible]

    def get_report(
        self, report_id: uuid.UUID, visible_node_ids: Collection[uuid.UUID]
    ) -> ReportRead:
        """El reporte con su resumen. Lanza `ReportNotFoundError` si no existe o si quien
        pregunta no ve alguno de sus nodos: las dos dan lo mismo, para no revelar que existe."""
        report = self.repository.get(report_id)
        nodes = self.repository.nodes_of([report_id])[report_id]
        if report is None or not nodes <= set(visible_node_ids):
            raise ReportNotFoundError(f"No existe el reporte {report_id}")
        return _read(report, nodes)

    def summarize(
        self, node_ids: Sequence[uuid.UUID], start: datetime, end: datetime
    ) -> ReportSummary:
        """Variables por nodo, riegos, análisis y alertas entre `start` y `end` (incluidos)."""
        return ReportSummary(
            nodes=[
                NodeSummary(
                    node_id=node_id,
                    variables={
                        variable: self.telemetry.variable_summary(node_id, variable, start, end)
                        for variable in REPORT_VARIABLES
                    },
                )
                for node_id in node_ids
            ],
            irrigation=self.irrigation.command_totals(node_ids, start, end),
            analysis=self.irrigation.analysis_totals(node_ids, start, end),
            alerts=self.alerts.count_created(node_ids, start, end),
        )


def _read(report: Report, node_ids: Collection[uuid.UUID]) -> ReportRead:
    summary = None if report.summary is None else ReportSummary.model_validate(report.summary)
    # El resumen guarda los nodos en el orden en que se pidieron; la tabla no tiene orden.
    ordered = [n.node_id for n in summary.nodes] if summary is not None else sorted(node_ids)
    return ReportRead(
        id=report.id,
        title=report.title,
        from_at=report.from_at,
        to_at=report.to_at,
        node_ids=ordered,
        created_at=report.created_at,
        created_by=report.created_by,
        status=report.status,
        summary=summary,
    )
