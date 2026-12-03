"""Consultas del dominio reports."""

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Report, ReportNode


class ReportRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, report: Report, node_ids: Sequence[uuid.UUID]) -> None:
        """Guarda el reporte con sus nodos en una sola transacción."""
        self.session.add(report)
        self.session.flush()
        self.session.add_all(ReportNode(report_id=report.id, node_id=n) for n in node_ids)
        self.session.commit()
        self.session.refresh(report)

    def get(self, report_id: uuid.UUID) -> Report | None:
        return self.session.get(Report, report_id)

    def newest_first(self) -> list[Report]:
        query = select(Report).order_by(Report.created_at.desc(), Report.id)
        return list(self.session.scalars(query))

    def nodes_of(self, report_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, set[uuid.UUID]]:
        """Nodos de cada reporte, en una consulta."""
        query = select(ReportNode.report_id, ReportNode.node_id).where(
            ReportNode.report_id.in_(report_ids)
        )
        found: dict[uuid.UUID, set[uuid.UUID]] = {report_id: set() for report_id in report_ids}
        for report_id, node_id in self.session.execute(query):
            found[report_id].add(node_id)
        return found
