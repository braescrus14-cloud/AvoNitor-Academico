"""Consultas del dominio irrigation."""

import uuid
from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from .history import AcceptedStart, HandWateringSpan
from .models import (
    AiModel,
    HandWatering,
    IrrigationCommand,
    IrrigationCommandEvent,
    IrrigationNodeSettings,
    Recommendation,
)


class IrrigationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_model(self, model_id: uuid.UUID) -> AiModel | None:
        return self.session.get(AiModel, model_id)

    def find_model(self, name: str, version: str) -> AiModel | None:
        query = select(AiModel).where(AiModel.name == name, AiModel.version == version)
        return self.session.scalar(query)

    def active_model(self, name: str) -> AiModel | None:
        query = select(AiModel).where(AiModel.name == name, AiModel.is_active)
        return self.session.scalar(query)

    def deactivate_models(self, name: str, keep: uuid.UUID) -> None:
        """Desactiva los modelos de la tarea `name` salvo `keep`, sin confirmar."""
        statement = (
            update(AiModel)
            .where(AiModel.name == name, AiModel.is_active, AiModel.id != keep)
            .values(is_active=False)
        )
        self.session.execute(statement)

    def get_recommendation(self, recommendation_id: uuid.UUID) -> Recommendation | None:
        return self.session.get(Recommendation, recommendation_id)

    def latest_recommendation(self, node_id: uuid.UUID) -> Recommendation | None:
        query = (
            select(Recommendation)
            .where(Recommendation.node_id == node_id)
            .order_by(Recommendation.created_at.desc())
            .limit(1)
        )
        return self.session.scalar(query)

    def recommendations_after(self, node_id: uuid.UUID, after: datetime) -> list[Recommendation]:
        """Las recomendaciones del nodo guardadas después de `after`, de la más vieja a la más
        nueva."""
        query = (
            select(Recommendation)
            .where(Recommendation.node_id == node_id, Recommendation.created_at > after)
            .order_by(Recommendation.created_at)
        )
        return list(self.session.scalars(query))

    def latest_quality(self, node_id: uuid.UUID) -> tuple[datetime, dict | None] | None:
        """`(created_at, quality)` de la última recomendación del nodo, sin el resto de la fila."""
        query = (
            select(Recommendation.created_at, Recommendation.quality)
            .where(Recommendation.node_id == node_id)
            .order_by(Recommendation.created_at.desc())
            .limit(1)
        )
        row = self.session.execute(query).first()
        return None if row is None else (row.created_at, row.quality)

    def qualities_after(
        self, node_id: uuid.UUID, after: datetime
    ) -> list[tuple[datetime, dict | None]]:
        """`(created_at, quality)` de las recomendaciones del nodo después de `after`, de la más
        vieja a la más nueva."""
        query = (
            select(Recommendation.created_at, Recommendation.quality)
            .where(Recommendation.node_id == node_id, Recommendation.created_at > after)
            .order_by(Recommendation.created_at)
        )
        return [(row.created_at, row.quality) for row in self.session.execute(query)]

    def last_recommendation_at(self, trigger: str) -> datetime | None:
        """Cuándo se guardó la última recomendación con ese disparo, de cualquier nodo."""
        query = select(func.max(Recommendation.created_at)).where(Recommendation.trigger == trigger)
        return self.session.scalar(query)

    def automatic_since(self, moment: datetime) -> bool:
        """True si hay alguna recomendación programada (`trigger=automatic`) desde `moment`."""
        query = select(Recommendation.id).where(
            Recommendation.trigger == "automatic", Recommendation.created_at >= moment
        )
        return self.session.scalar(query.limit(1)) is not None

    def list_recommendations(
        self, node_ids: Sequence[uuid.UUID], limit: int
    ) -> list[Recommendation]:
        query = (
            select(Recommendation)
            .where(Recommendation.node_id.in_(node_ids))
            .order_by(Recommendation.created_at.desc())
            .limit(limit)
        )
        return list(self.session.scalars(query))

    def recommendation_totals(
        self, node_ids: Sequence[uuid.UUID], start: datetime, end: datetime
    ) -> tuple[int, int]:
        """`(análisis, recomendaron regar)` de esos nodos con `created_at` entre las dos horas."""
        query = select(
            func.count(), func.count().filter(Recommendation.irrigation_recommended)
        ).where(Recommendation.node_id.in_(node_ids), Recommendation.created_at.between(start, end))
        runs, recommended = self.session.execute(query).one()
        return runs, recommended

    def start_totals(
        self, node_ids: Sequence[uuid.UUID], start: datetime, end: datetime
    ) -> tuple[int, int, Decimal | None]:
        """`(riegos, completos, litros)` de las órdenes `start` emitidas entre las dos horas."""
        query = select(
            func.count(),
            func.count().filter(IrrigationCommand.end_reason == "completed"),
            func.sum(IrrigationCommand.water_volume_l),
        ).where(
            IrrigationCommand.node_id.in_(node_ids),
            IrrigationCommand.action == "start",
            IrrigationCommand.issued_at.between(start, end),
        )
        count, completed, water_l = self.session.execute(query).one()
        return count, completed, water_l

    def node_settings(self, node_id: uuid.UUID) -> IrrigationNodeSettings | None:
        return self.session.get(IrrigationNodeSettings, node_id)

    def list_commands(self, node_ids: Sequence[uuid.UUID], limit: int) -> list[IrrigationCommand]:
        """Las `limit` órdenes más recientes de esos nodos, de la más nueva a la más vieja."""
        query = (
            select(IrrigationCommand)
            .where(IrrigationCommand.node_id.in_(node_ids))
            .order_by(IrrigationCommand.issued_at.desc())
            .limit(limit)
        )
        return list(self.session.scalars(query))

    def unfinished_starts(
        self, node_id: uuid.UUID, issued_after: datetime
    ) -> list[IrrigationCommand]:
        """Órdenes `start` del nodo sin `finished_at` emitidas después de `issued_after`."""
        query = (
            select(IrrigationCommand)
            .where(
                IrrigationCommand.node_id == node_id,
                IrrigationCommand.action == "start",
                IrrigationCommand.finished_at.is_(None),
                IrrigationCommand.issued_at > issued_after,
            )
            .order_by(IrrigationCommand.issued_at.desc())
        )
        return list(self.session.scalars(query))

    def get_command(self, command_id: uuid.UUID) -> IrrigationCommand | None:
        return self.session.get(IrrigationCommand, command_id)

    def claim_unsent(self, issued_from: datetime) -> list[IrrigationCommand]:
        """Órdenes sin enviar ni cerrar emitidas desde `issued_from`, bloqueadas para esta
        transacción. `SKIP LOCKED` deja a otra copia del ingestor las que ya tomó una."""
        query = (
            select(IrrigationCommand)
            .where(
                IrrigationCommand.sent_at.is_(None),
                IrrigationCommand.finished_at.is_(None),
                IrrigationCommand.issued_at >= issued_from,
            )
            .order_by(IrrigationCommand.issued_at)
            .with_for_update(skip_locked=True)
        )
        return list(self.session.scalars(query))

    def unanswered_starts(self, waiting_since: datetime) -> list[IrrigationCommand]:
        """`start` sin cerrar y sin ningún ack, enviados (o emitidos, si no se enviaron)
        antes de `waiting_since`."""
        acked = select(IrrigationCommandEvent.command_id).where(
            IrrigationCommandEvent.command_id == IrrigationCommand.command_id
        )
        query = select(IrrigationCommand).where(
            IrrigationCommand.action == "start",
            IrrigationCommand.finished_at.is_(None),
            func.coalesce(IrrigationCommand.sent_at, IrrigationCommand.issued_at) < waiting_since,
            ~acked.exists(),
        )
        return list(self.session.scalars(query))

    def closed_since(
        self, finished_from: datetime, end_reasons: Sequence[str]
    ) -> list[IrrigationCommand]:
        """Órdenes cerradas desde `finished_from` con alguno de esos motivos."""
        query = select(IrrigationCommand).where(
            IrrigationCommand.finished_at >= finished_from,
            IrrigationCommand.end_reason.in_(end_reasons),
        )
        return list(self.session.scalars(query))

    def water_rows(
        self, node_ids: Sequence[uuid.UUID], issued_from: datetime
    ) -> list[tuple[datetime, Decimal]]:
        """`(emitida, litros)` de las órdenes de esos nodos emitidas desde `issued_from` que ya
        tienen litros, de la más vieja a la más nueva."""
        query = (
            select(IrrigationCommand.issued_at, IrrigationCommand.water_volume_l)
            .where(
                IrrigationCommand.node_id.in_(node_ids),
                IrrigationCommand.issued_at >= issued_from,
                IrrigationCommand.water_volume_l.is_not(None),
            )
            .order_by(IrrigationCommand.issued_at)
        )
        return [(issued_at, liters) for issued_at, liters in self.session.execute(query)]

    def water_since(self, node_id: uuid.UUID, issued_from: datetime) -> Decimal:
        """Litros de las órdenes del nodo emitidas desde `issued_from` que ya tienen litros."""
        query = select(func.coalesce(func.sum(IrrigationCommand.water_volume_l), 0)).where(
            IrrigationCommand.node_id == node_id, IrrigationCommand.issued_at >= issued_from
        )
        return Decimal(self.session.scalar(query))

    def events_of(
        self, command_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, list[IrrigationCommandEvent]]:
        """Los acks de cada orden, del más viejo al más nuevo."""
        events: dict[uuid.UUID, list[IrrigationCommandEvent]] = {i: [] for i in command_ids}
        if not command_ids:
            return events
        query = (
            select(IrrigationCommandEvent)
            .where(IrrigationCommandEvent.command_id.in_(command_ids))
            .order_by(IrrigationCommandEvent.received_at)
        )
        for event in self.session.scalars(query):
            events[event.command_id].append(event)
        return events

    def accepted_starts(
        self, node_id: uuid.UUID, accepted_from: datetime, accepted_to: datetime
    ) -> list[AcceptedStart]:
        """Órdenes `start` del nodo cuyo primer `accepted` cae en `[accepted_from, accepted_to)`."""
        accepted = _first_ack("accepted")
        completed = _first_ack("completed")
        query = (
            select(
                accepted.c.received_at,
                IrrigationCommand.duration_s,
                completed.c.received_at,
                IrrigationCommand.finished_at,
            )
            .join(accepted, accepted.c.command_id == IrrigationCommand.command_id)
            .outerjoin(completed, completed.c.command_id == IrrigationCommand.command_id)
            .where(
                IrrigationCommand.node_id == node_id,
                IrrigationCommand.action == "start",
                accepted.c.received_at >= accepted_from,
                accepted.c.received_at < accepted_to,
            )
        )
        return [AcceptedStart(*row) for row in self.session.execute(query)]

    def hand_watering_spans(
        self, node_id: uuid.UUID, watered_from: datetime, watered_to: datetime
    ) -> list[HandWateringSpan]:
        """Riegos a mano del nodo con `watered_at` en `[watered_from, watered_to)`."""
        query = select(HandWatering.watered_at, HandWatering.duration_min).where(
            HandWatering.node_id == node_id,
            HandWatering.watered_at >= watered_from,
            HandWatering.watered_at < watered_to,
        )
        return [HandWateringSpan(*row) for row in self.session.execute(query)]

    def list_hand_waterings(
        self,
        farm_ids: Sequence[uuid.UUID],
        node_id: uuid.UUID | None,
        watered_from: datetime | None,
        watered_to: datetime | None,
        limit: int,
    ) -> list[HandWatering]:
        """Riegos a mano de esas fincas, del más reciente al más viejo."""
        query = select(HandWatering).where(HandWatering.farm_id.in_(farm_ids))
        if node_id is not None:
            query = query.where(HandWatering.node_id == node_id)
        if watered_from is not None:
            query = query.where(HandWatering.watered_at >= watered_from)
        if watered_to is not None:
            query = query.where(HandWatering.watered_at <= watered_to)
        query = query.order_by(HandWatering.watered_at.desc(), HandWatering.id.desc())
        return list(self.session.scalars(query.limit(limit)))

    def get_hand_watering(self, watering_id: int) -> HandWatering | None:
        return self.session.get(HandWatering, watering_id)

    def delete(self, entity: object) -> None:
        self.session.delete(entity)

    def add(self, entity: object) -> None:
        self.session.add(entity)

    def flush(self) -> None:
        self.session.flush()

    def save(self) -> None:
        self.session.commit()


def _first_ack(status: str):
    """Primer ack `status` de cada orden: un reenvío de QoS 1 puede repetirlo."""
    return (
        select(
            IrrigationCommandEvent.command_id,
            func.min(IrrigationCommandEvent.received_at).label("received_at"),
        )
        .where(IrrigationCommandEvent.status == status)
        .group_by(IrrigationCommandEvent.command_id)
        .subquery()
    )
