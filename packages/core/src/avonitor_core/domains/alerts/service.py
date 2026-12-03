"""Casos de uso de las alertas: listarlas, cambiar su estado, sus reglas con umbral y
generarlas (RF-12, RF-13, CU-07, CU-12).

Lee nodos, lecturas y órdenes de riego a través de `DeviceService`, `TelemetryService` e
`IrrigationService` (`alerts ──► telemetry, irrigation, devices` en `dominios.md`).
"""

import uuid
from collections.abc import Collection, Sequence
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from avonitor_core.domains.devices.schemas import NodeRead
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import FarmRead
from avonitor_core.domains.irrigation.service import IrrigationService
from avonitor_core.domains.telemetry.schemas import TelemetryReadingRead
from avonitor_core.domains.telemetry.service import TelemetryService
from avonitor_core.utc import as_utc

from . import anomalies, rules
from .defaults import DEFAULT_RULES
from .models import Alert, AlertRule
from .repository import AlertRepository
from .schemas import AlertRead, AlertRuleCreate, AlertRuleRead, AlertRuleUpdate, NewAlert

# `datos-api.md` («PATCH /alerts»): solo se avanza new → seen → resolved o new → resolved.
ALLOWED_TRANSITIONS = {"new": {"seen", "resolved"}, "seen": {"resolved"}, "resolved": set()}
# Orden de `GET /alerts`: nuevas primero, más graves primero y más recientes primero.
STATUS_ORDER = {"new": 0, "seen": 1, "resolved": 2}
SEVERITY_ORDER = {"critical": 0, "warning": 1, "info": 2}
# Solo se miran las órdenes cerradas en la última hora [PROVISIONAL]: la revisión corre cada
# pocos segundos, y así la primera vez no llena el panel con fallas viejas.
COMMAND_LOOKBACK = timedelta(hours=1)


class AlertNotFoundError(LookupError):
    """No existe la alerta o es de una finca que el usuario no ve."""


class AlertTransitionError(ValueError):
    """El cambio de estado no está permitido (por ejemplo, de `resolved` a `new`)."""


class AlertRuleNotFoundError(LookupError):
    """No existe la regla o es de una finca que el usuario no ve."""


class InvalidThresholdError(ValueError):
    """El umbral está fuera del rango físico de la variable."""


class NotAnAnomalyError(ValueError):
    """«¿Fue correcta?» solo se responde en las alertas del detector (`anomaly`)."""


class AlertService:
    """Única puerta de entrada al dominio alerts."""

    def __init__(self, session: Session) -> None:
        self.repository = AlertRepository(session)
        self.devices = DeviceService(session)
        self.irrigation = IrrigationService(session)
        self.telemetry = TelemetryService(session)

    def list_alerts(
        self, farms: Sequence[FarmRead], statuses: Collection[str] | None = None
    ) -> list[AlertRead]:
        """Alertas de esas fincas, ordenadas como las pide la web. Quien llama decide qué
        fincas ve el usuario (`AuthService.visible_farms`)."""
        found = self.repository.list_for_farms([farm.id for farm in farms], statuses)
        found.sort(key=lambda a: as_utc(a.created_at), reverse=True)
        found.sort(key=lambda a: (STATUS_ORDER[a.status], SEVERITY_ORDER[a.severity]))
        return [AlertRead.model_validate(alert) for alert in found]

    def count_created(self, node_ids: Collection[uuid.UUID], start: datetime, end: datetime) -> int:
        """Alertas de esos nodos creadas entre `start` y `end` (los dos incluidos)."""
        if not node_ids:
            return 0
        return self.repository.count_created(node_ids, as_utc(start), as_utc(end))

    def update_status(
        self, alert_id: uuid.UUID, farms: Sequence[FarmRead], status: str, now: datetime
    ) -> AlertRead:
        """Marca la alerta vista o resuelta. `AlertNotFoundError` si no está en esas fincas
        (la API responde 404 sin revelar si existe); `AlertTransitionError` si no se puede."""
        alert = self.repository.get(alert_id)
        if alert is None or alert.farm_id not in {farm.id for farm in farms}:
            raise AlertNotFoundError(f"No existe la alerta {alert_id}")
        if status not in ALLOWED_TRANSITIONS[alert.status]:
            raise AlertTransitionError(f"Una alerta {alert.status} no puede pasar a {status}")
        moment = as_utc(now)
        alert.status, alert.updated_at = status, moment
        if status == "resolved":
            alert.resolved_at = moment
        self.repository.save()
        return AlertRead.model_validate(alert)

    def answer_feedback(
        self,
        alert_id: uuid.UUID,
        farms: Sequence[FarmRead],
        correct: bool,
        user_id: uuid.UUID,
        now: datetime,
    ) -> AlertRead:
        """Guarda la respuesta a «¿Fue correcta?» de una alerta del detector (ADR 0013); una
        respuesta nueva reemplaza a la anterior. `AlertNotFoundError` si no está en esas fincas
        y `NotAnAnomalyError` si no es del detector."""
        alert = self.repository.get(alert_id)
        if alert is None or alert.farm_id not in {farm.id for farm in farms}:
            raise AlertNotFoundError(f"No existe la alerta {alert_id}")
        if alert.kind != "anomaly":
            raise NotAnAnomalyError("Solo las alertas del modelo se responden con «¿Fue correcta?»")
        alert.feedback, alert.feedback_at, alert.feedback_by = correct, as_utc(now), user_id
        self.repository.save()
        return AlertRead.model_validate(alert)

    def mark_displayed(
        self, alert_ids: Collection[uuid.UUID], farms: Sequence[FarmRead], now: datetime
    ) -> int:
        """Registra la primera vez que una web mostró esas alertas (P-10, RNF-04) y devuelve
        cuántas marcó. Ignora las que no son de esas fincas o ya se habían mostrado, sin
        error: dos pestañas abiertas avisan las mismas y vale la primera."""
        if not alert_ids or not farms:
            return 0
        marked = self.repository.mark_displayed(
            set(alert_ids), {farm.id for farm in farms}, as_utc(now)
        )
        self.repository.save()
        return marked

    def rules_of_farm(self, farm_id: uuid.UUID) -> list[AlertRuleRead]:
        """Las reglas con umbral de la finca y de sus nodos (`alert_rules`)."""
        return [AlertRuleRead.model_validate(r) for r in self.repository.rules_of_farm(farm_id)]

    def rules_of_farms(self, farms: Sequence[FarmRead]) -> list[AlertRuleRead]:
        """Las reglas de esas fincas y de sus nodos, activas o no, por finca y nombre."""
        return [rule for farm in farms for rule in self.rules_of_farm(farm.id)]

    def update_rule(
        self, rule_id: uuid.UUID, farms: Sequence[FarmRead], data: AlertRuleUpdate
    ) -> AlertRuleRead:
        """Ajusta el umbral, la gravedad o si la regla está activa (RF-12, P-36).

        Vale para las alertas que se generen desde ahora; las ya creadas no cambian. Lanza
        `AlertRuleNotFoundError` si no está en esas fincas (la API responde 404 sin revelar si
        existe) e `InvalidThresholdError` si el umbral sale del rango de la variable.
        """
        rule = self.repository.get_rule(rule_id)
        if rule is None or rule.farm_id not in {farm.id for farm in farms}:
            raise AlertRuleNotFoundError(f"No existe la regla {rule_id}")
        changes = data.model_dump(exclude_unset=True)
        threshold = changes.get("threshold_value")
        if threshold is not None:
            low, high = rules.METRIC_LIMITS[rule.metric_key]
            if not low <= threshold <= high:
                raise InvalidThresholdError(
                    f"El umbral de {rules.METRICS[rule.metric_key][0]} va de {low} a {high}"
                )
        for field, value in changes.items():
            setattr(rule, field, value)
        self.repository.save()
        return AlertRuleRead.model_validate(rule)

    def add_rule(self, data: AlertRuleCreate) -> AlertRuleRead:
        """Guarda una regla. Si el nodo no es de esa finca, la FK compuesta la rechaza."""
        rule = AlertRule(**data.model_dump())
        self.repository.add_rule(rule)
        self.repository.save()
        return AlertRuleRead.model_validate(rule)

    def add_default_rules(self, farm_id: uuid.UUID) -> list[AlertRuleRead]:
        """Crea las reglas de `defaults.py` que la finca todavía no tiene (misma variable y
        mismo operador, para toda la finca) y devuelve las nuevas. Correrla dos veces no
        duplica nada, ni pisa un umbral que la finca ya ajustó."""
        existing = {
            (rule.metric_key, rule.operator)
            for rule in self.repository.rules_of_farm(farm_id)
            if rule.node_id is None
        }
        created = []
        for default in DEFAULT_RULES:
            if (default.metric_key, default.operator) in existing:
                continue
            rule = AlertRule(farm_id=farm_id, **default._asdict())
            self.repository.add_rule(rule)
            created.append(rule)
        self.repository.save()
        return [AlertRuleRead.model_validate(rule) for rule in created]

    def raise_due(self, now: datetime) -> list[AlertRead]:
        """Crea las alertas que faltan y devuelve las nuevas. Se puede llamar cada pocos
        segundos: nunca repite una alerta (ver los índices únicos de `alerts`). Antes cierra
        las de desconexión de los nodos que ya volvieron (`_recovered`).

        Lee la última lectura y las últimas alertas una sola vez por vuelta y las comparte
        entre las revisiones: cada consulta cuenta en el tráfico de salida de Supabase.
        """
        moment = as_utc(now)
        nodes = {node.id: node for node in self.devices.active_nodes()}
        latest = self._latest_readings(nodes)
        last_alerts = self.repository.last_alert_times()
        self._recovered(nodes, latest, moment)
        due = [
            *self._offline(nodes, latest, last_alerts.offline, now),
            *self._failed_irrigation(nodes, moment),
            *self._thresholds(nodes, latest, last_alerts.threshold, moment),
            *self._anomalies(nodes, last_alerts.anomaly, moment),
        ]
        return self._create(due, now)

    def raise_for_reading(self, node_id: uuid.UUID, now: datetime) -> list[AlertRead]:
        """Revisa las reglas con umbral del nodo justo después de guardar su lectura y crea las
        alertas que falten. Así la alerta aparece en ≤ 10 s (RNF-04) sin que la revisión
        periódica tenga que correr cada pocos segundos."""
        node = self.devices.get_node(node_id)
        if not node.is_active:
            return []
        nodes = {node.id: node}
        last_alerts = self.repository.last_alert_times()
        latest = self._latest_readings(nodes)
        return self._create(
            self._thresholds(nodes, latest, last_alerts.threshold, as_utc(now)), now
        )

    def _create(self, due: list[NewAlert], now: datetime) -> list[AlertRead]:
        created = []
        for new in due:
            alert = Alert(**new.model_dump(), created_at=now, updated_at=now)
            if self.repository.add_once(alert):
                created.append(alert)
        self.repository.save()
        return [AlertRead.model_validate(alert) for alert in created]

    def _latest_readings(self, nodes: dict) -> dict[uuid.UUID, TelemetryReadingRead]:
        """La última lectura de cada nodo; un nodo que nunca mandó datos no aparece."""
        latest = {}
        for node_id in nodes:
            readings = self.telemetry.latest_readings(node_id, limit=1)
            if readings:
                latest[node_id] = readings[0]
        return latest

    def _recovered(self, nodes: dict, latest: dict, now: datetime) -> None:
        """Cierra sola la alerta de desconexión de un nodo que volvió a conectarse y a mandar
        datos, y anota cuándo volvió: así la bandeja solo muestra caídas que siguen. Una nueva
        caída después crea otra alerta (`_offline` compara con la fecha de esta)."""
        for alert in self.repository.open_offline_alerts():
            if alert.node_id not in nodes:
                continue
            status = self.devices.get_status(alert.node_id)
            reading = latest.get(alert.node_id)
            last_reading_at = None if reading is None else reading.received_at
            back = rules.back_since(status, last_reading_at, now)
            if back is None or back <= as_utc(alert.created_at):
                continue
            alert.status, alert.resolved_at, alert.updated_at = "resolved", now, now
            alert.description = (alert.description or "") + rules.recovered_note(back)

    def _offline(
        self, nodes: dict, latest: dict, last_alerts: dict, now: datetime
    ) -> list[NewAlert]:
        """Una alerta por caída (desconexión o más de 10 min sin datos): solo si empezó después
        de la última alerta del nodo. Así, resolverla mientras sigue caído no la vuelve a
        crear. Las dos usan `node_offline`: un nodo desconectado tampoco manda datos."""
        due = []
        for node in nodes.values():
            status = self.devices.get_status(node.id)
            reading = latest.get(node.id)
            last_reading_at = None if reading is None else reading.received_at
            since = rules.down_since(status, last_reading_at, now)
            last = last_alerts.get(node.id)
            if since is None or (last is not None and since <= last):
                continue
            if status is not None and not status.online:
                due.append(rules.offline_alert(node, status))
            else:
                due.append(rules.silent_alert(node, last_reading_at))
        return [alert for alert in due if alert is not None]

    def _failed_irrigation(self, nodes: dict, now: datetime) -> list[NewAlert]:
        closed = self.irrigation.closed_since(now - COMMAND_LOOKBACK, rules.FAILED_IRRIGATION)
        already = self.repository.command_ids_with_alert([c.command_id for c in closed])
        due = []
        for command in closed:
            node = nodes.get(command.node_id)
            if node is not None and command.command_id not in already:
                due.append(rules.irrigation_alert(node, command))
        return [alert for alert in due if alert is not None]

    def _thresholds(
        self, nodes: dict, latest: dict, last_alerts: dict, now: datetime
    ) -> list[NewAlert]:
        """Una alerta por episodio cada vez que la última lectura de un nodo cruza una regla.

        Solo cuentan lecturas de los últimos 10 min: un nodo callado ya tiene su alerta de
        «sin datos». Después de una alerta, la misma regla vuelve a avisar en ese nodo solo si
        entretanto llegó una lectura normal; resolverla con la variable todavía fuera del
        umbral no la repite.
        """
        rules_by_farm: dict = {}
        for rule in self.repository.active_rules({node.farm_id for node in nodes.values()}):
            rules_by_farm.setdefault(rule.farm_id, []).append(AlertRuleRead.model_validate(rule))
        due = []
        for node in nodes.values():
            reading = latest.get(node.id)
            if reading is None or now - as_utc(reading.received_at) > rules.MAX_SILENCE:
                continue
            for rule in _rules_for(node, rules_by_farm.get(node.farm_id, [])):
                value = rules.crossed_value(rule, reading)
                if value is None:
                    continue
                last = last_alerts.get((rule.id, node.id))
                if last is not None and not self.telemetry.has_reading_after(
                    node.id,
                    last,
                    rule.metric_key,
                    rules.RECOVERED[rule.operator],
                    Decimal(str(rule.threshold_value)),
                ):
                    continue
                due.append(rules.threshold_alert(node, rule, value, reading))
        return due

    def _anomalies(self, nodes: dict, last_alerts: dict, now: datetime) -> list[NewAlert]:
        """Una alerta por episodio de cada hallazgo del detector en la última revisión del nodo
        (`anomalies.py`). Después de una alerta, la misma revisión vuelve a avisar solo si
        entretanto hubo una revisión sin ese hallazgo: resolverla con la falla todavía presente
        no la repite. Lee solo la calidad de cada recomendación, no sus `inputs` ni el modelo."""
        due = []
        for node in nodes.values():
            latest = self.irrigation.latest_quality(node.id)
            if latest is None or latest.quality is None or not anomalies.is_fresh(latest, now):
                continue
            for finding in latest.quality.findings:
                last = last_alerts.get((node.id, finding.check))
                if last is not None and not anomalies.recovered(
                    finding.check, self.irrigation.qualities_after(node.id, last)
                ):
                    continue
                due.append(anomalies.anomaly_alert(node, finding, latest.quality.model_version))
        return due


def _rules_for(node: NodeRead, farm_rules: list[AlertRuleRead]) -> list[AlertRuleRead]:
    """Las reglas que valen para el nodo: las suyas y las de la finca, salvo que el nodo
    tenga una propia para la misma variable y el mismo operador (la del nodo manda)."""
    own = {(r.metric_key, r.operator) for r in farm_rules if r.node_id == node.id}
    return [
        rule
        for rule in farm_rules
        if rule.node_id == node.id
        or (rule.node_id is None and (rule.metric_key, rule.operator) not in own)
    ]
