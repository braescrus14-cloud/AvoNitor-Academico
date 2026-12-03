"""Consultas del dominio alerts."""

import uuid
from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from avonitor_core.utc import as_utc

from .models import Alert, AlertRule


@dataclass
class LastAlertTimes:
    """Cuándo se creó la última alerta de cada tipo, por la clave que la repite o no."""

    offline: dict[uuid.UUID, datetime] = field(default_factory=dict)
    threshold: dict[tuple[uuid.UUID, uuid.UUID], datetime] = field(default_factory=dict)
    anomaly: dict[tuple[uuid.UUID, str], datetime] = field(default_factory=dict)


class AlertRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_for_farms(
        self, farm_ids: Collection[uuid.UUID], statuses: Collection[str] | None
    ) -> list[Alert]:
        query = select(Alert).where(Alert.farm_id.in_(farm_ids))
        if statuses:
            query = query.where(Alert.status.in_(statuses))
        return list(self.session.scalars(query))

    def count_created(self, node_ids: Collection[uuid.UUID], start: datetime, end: datetime) -> int:
        query = select(func.count()).where(
            Alert.node_id.in_(node_ids), Alert.created_at.between(start, end)
        )
        return self.session.scalar(query) or 0

    def get(self, alert_id: uuid.UUID) -> Alert | None:
        return self.session.get(Alert, alert_id)

    def mark_displayed(
        self, alert_ids: Collection[uuid.UUID], farm_ids: Collection[uuid.UUID], moment: datetime
    ) -> int:
        """Pone `displayed_at` a las alertas de esas fincas que aún no lo tenían. Devuelve
        cuántas marcó; una ya mostrada conserva su primera hora."""
        result = self.session.execute(
            update(Alert)
            .where(
                Alert.id.in_(alert_ids),
                Alert.farm_id.in_(farm_ids),
                Alert.displayed_at.is_(None),
            )
            .values(displayed_at=moment)
        )
        return result.rowcount or 0

    def open_offline_alerts(self) -> list[Alert]:
        """Las alertas de desconexión que siguen abiertas (nuevas o vistas)."""
        query = select(Alert).where(Alert.kind == "node_offline", Alert.status != "resolved")
        return list(self.session.scalars(query))

    def command_ids_with_alert(self, command_ids: Sequence[uuid.UUID]) -> set[uuid.UUID]:
        if not command_ids:
            return set()
        query = select(Alert.command_id).where(Alert.command_id.in_(command_ids))
        return set(self.session.scalars(query))

    def add_once(self, alert: Alert) -> bool:
        """Agrega la alerta si los índices únicos lo permiten. `False` si otro proceso ya la
        creó (misma orden o nodo con una desconexión abierta): no es un error."""
        try:
            with self.session.begin_nested():
                self.session.add(alert)
        except IntegrityError:
            return False
        return True

    def rules_of_farm(self, farm_id: uuid.UUID) -> list[AlertRule]:
        """Las reglas de la finca y de sus nodos, activas o no."""
        query = select(AlertRule).where(AlertRule.farm_id == farm_id).order_by(AlertRule.name)
        return list(self.session.scalars(query))

    def get_rule(self, rule_id: uuid.UUID) -> AlertRule | None:
        return self.session.get(AlertRule, rule_id)

    def active_rules(self, farm_ids: Collection[uuid.UUID]) -> list[AlertRule]:
        query = select(AlertRule).where(AlertRule.farm_id.in_(farm_ids), AlertRule.is_active)
        return list(self.session.scalars(query))

    def last_alert_times(self) -> LastAlertTimes:
        """Cuándo se creó la última alerta, resuelta o no, de cada nodo (desconexión), de cada
        regla en cada nodo (umbral) y de cada revisión del detector en cada nodo (anomalía).

        Una sola consulta en vez de una por tipo: la revisión de alertas corre cada pocos
        segundos y cada viaje a la base cuenta en el tráfico de salida de Supabase.
        """
        query = (
            select(
                Alert.kind,
                Alert.node_id,
                Alert.rule_id,
                Alert.check_key,
                func.max(Alert.created_at),
            )
            .where(Alert.kind.in_(("node_offline", "threshold", "anomaly")))
            .group_by(Alert.kind, Alert.node_id, Alert.rule_id, Alert.check_key)
        )
        times = LastAlertTimes()
        for kind, node_id, rule_id, check_key, created_at in self.session.execute(query):
            at = as_utc(created_at)
            if kind == "node_offline":
                times.offline[node_id] = max(at, times.offline.get(node_id, at))
            elif kind == "threshold":
                times.threshold[(rule_id, node_id)] = at
            else:
                times.anomaly[(node_id, check_key)] = at
        return times

    def add_rule(self, rule: AlertRule) -> None:
        self.session.add(rule)

    def save(self) -> None:
        self.session.commit()
