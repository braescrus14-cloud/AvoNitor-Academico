"""Alertas de nodo desconectado y de riegos que terminan mal (RF-13, CU-12)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError

from avonitor_core.domains.alerts.defaults import DEFAULT_RULES
from avonitor_core.domains.alerts.models import Alert, AlertRule
from avonitor_core.domains.alerts.rules import OFFLINE_GRACE
from avonitor_core.domains.alerts.schemas import AlertRuleCreate, AlertRuleUpdate
from avonitor_core.domains.alerts.service import (
    COMMAND_LOOKBACK,
    AlertNotFoundError,
    AlertRuleNotFoundError,
    AlertService,
    AlertTransitionError,
    InvalidThresholdError,
)
from avonitor_core.domains.devices.schemas import NodeCreate, NodeStatusUpdate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import FarmCreate, PlotCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.irrigation.schemas import CommandAck, CommandCreate
from avonitor_core.domains.irrigation.service import ORDER_TIMEOUT, IrrigationService
from avonitor_core.domains.telemetry.schemas import TelemetryReadingCreate
from avonitor_core.domains.telemetry.service import TelemetryService

NOW = datetime(2026, 11, 21, 14, 0, tzinfo=UTC)  # 09:00 en la finca (UTC-5)


@pytest.fixture
def farms(session):
    """Dos fincas con un nodo cada una: `nodo-01` en finca-uts y `nodo-09` en finca-dos."""
    service, devices, created = FarmService(session), DeviceService(session), {}
    for mqtt_farm_id, mqtt_node_id in (("finca-uts", "nodo-01"), ("finca-dos", "nodo-09")):
        farm = service.create_farm(
            FarmCreate(
                mqtt_farm_id=mqtt_farm_id,
                name=mqtt_farm_id,
                municipality="Bucaramanga, Santander",
                latitude=Decimal("7.1"),
                longitude=Decimal("-73.1"),
            )
        )
        plot = service.add_plot(mqtt_farm_id, PlotCreate(name="Lote"))
        node = devices.register_node(
            NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id=mqtt_node_id, name="Nodo")
        )
        devices.update_status(node.id, NodeStatusUpdate(online=True, received_at=NOW))
        created[mqtt_farm_id] = (farm, node)
    return created


def disconnect(session, node, at=NOW):
    DeviceService(session).update_status(node.id, NodeStatusUpdate(online=False, received_at=at))


def online(session, node, at):
    DeviceService(session).update_status(node.id, NodeStatusUpdate(online=True, received_at=at))


def scheduled_start(session, node, at=NOW, duration_s=300):
    data = CommandCreate(node_id=node.id, action="start", duration_s=duration_s, origin="schedule")
    return IrrigationService(session).create_command(data, at)


def test_a_disconnected_node_raises_one_critical_alert(session, farms):
    farm, node = farms["finca-uts"]
    disconnect(session, node, NOW - timedelta(minutes=3))
    service = AlertService(session)
    [alert] = service.raise_due(NOW)
    assert (alert.kind, alert.severity, alert.status) == ("node_offline", "critical", "new")
    assert (alert.farm_id, alert.node_id) == (farm.id, node.id)
    assert "el 21 de nov. a las 8:57 a. m." in alert.description  # hora de la finca, no UTC
    # Se revisa cada pocos segundos: mientras siga caído no se repite.
    assert service.raise_due(NOW + timedelta(seconds=5)) == []
    assert service.raise_due(NOW + timedelta(minutes=30)) == []


def test_a_reconnection_of_seconds_raises_nothing(session, farms):
    """El 25 y 26-11 el nodo real se reconectó 4 veces en una noche, en segundos cada vez."""
    _, node = farms["finca-uts"]
    reading(session, node, NOW - timedelta(minutes=1))
    disconnect(session, node, NOW)
    service = AlertService(session)
    assert service.raise_due(NOW + timedelta(seconds=30)) == []
    online(session, node, NOW + timedelta(seconds=40))
    reading(session, node, NOW + timedelta(minutes=1), seq=1)
    assert service.raise_due(NOW + timedelta(minutes=4)) == []
    # Si de verdad sigue caído pasados `OFFLINE_GRACE`, sí avisa.
    disconnect(session, node, NOW + timedelta(minutes=5))
    assert service.raise_due(NOW + timedelta(minutes=5, seconds=30)) == []
    assert len(service.raise_due(NOW + timedelta(minutes=5) + OFFLINE_GRACE)) == 1


def test_the_alert_closes_itself_when_the_node_comes_back(session, farms):
    farm, node = farms["finca-uts"]
    reading(session, node, NOW - timedelta(minutes=1))
    disconnect(session, node, NOW)
    service = AlertService(session)
    [alert] = service.raise_due(NOW + OFFLINE_GRACE)
    # Conectado otra vez, pero sin lecturas nuevas: todavía no se cierra.
    online(session, node, NOW + timedelta(minutes=10))
    service.raise_due(NOW + timedelta(minutes=10))
    assert service.list_alerts([farm])[0].status == "new"
    # Manda datos: se cierra sola y dice cuándo volvió.
    reading(session, node, NOW + timedelta(minutes=11), seq=1)
    assert service.raise_due(NOW + timedelta(minutes=11, seconds=3)) == []
    [closed] = service.list_alerts([farm])
    assert (closed.id, closed.status) == (alert.id, "resolved")
    assert closed.resolved_at is not None
    assert closed.description.endswith(
        "Se cerró sola el 21 de nov. a las 9:11 a. m., cuando el nodo volvió a mandar datos."
    )
    # Una caída nueva después es otra alerta.
    disconnect(session, node, NOW + timedelta(minutes=20))
    assert len(service.raise_due(NOW + timedelta(minutes=20) + OFFLINE_GRACE)) == 1


def test_resolving_while_still_offline_does_not_raise_it_again(session, farms):
    farm, node = farms["finca-uts"]
    disconnect(session, node)
    service = AlertService(session)
    [alert] = service.raise_due(NOW + OFFLINE_GRACE)
    service.update_status(alert.id, [farm], "resolved", NOW + timedelta(minutes=4))
    # Es la misma caída: quien la resolvió ya la vio (pasó al probarlo en la web).
    assert service.raise_due(NOW + timedelta(minutes=5)) == []
    # Se reconecta y se vuelve a caer: esa caída sí avisa.
    online(session, node, NOW + timedelta(minutes=6))
    disconnect(session, node, NOW + timedelta(minutes=7))
    assert len(service.raise_due(NOW + timedelta(minutes=7) + OFFLINE_GRACE)) == 1


def reading(session, node, at, seq=0, soil=Decimal("40.0")):
    TelemetryService(session).record_reading(
        TelemetryReadingCreate(
            node_id=node.id,
            observed_at=at,
            received_at=at,
            seq=seq,
            schema_version="telemetry.v2",
            soil_moisture_pct=soil,
        )
    )


def test_a_connected_node_without_data_for_10_min_raises_one_alert(session, farms):
    farm, node = farms["finca-uts"]
    reading(session, node, NOW)
    service = AlertService(session)
    # Nueve minutos sin datos todavía es normal (el firmware lee cada minuto).
    assert service.raise_due(NOW + timedelta(minutes=9)) == []
    [alert] = service.raise_due(NOW + timedelta(minutes=10, seconds=1))
    assert (alert.kind, alert.title) == ("node_offline", "Nodo no está mandando datos")
    assert "el 21 de nov. a las 9:00 a. m." in alert.description
    assert "sigue conectado" in alert.description
    assert service.raise_due(NOW + timedelta(minutes=13)) == []
    # Vuelve a mandar datos: se cierra sola. Si se calla otra vez, es otra caída.
    reading(session, node, NOW + timedelta(minutes=20), seq=1)
    assert service.raise_due(NOW + timedelta(minutes=20, seconds=3)) == []
    assert service.list_alerts([farm])[0].status == "resolved"
    assert len(service.raise_due(NOW + timedelta(minutes=31))) == 1


def test_a_node_that_never_sent_data_raises_nothing(session, farms):
    assert AlertService(session).raise_due(NOW + timedelta(hours=2)) == []


def test_an_online_node_raises_nothing(session, farms):
    assert AlertService(session).raise_due(NOW) == []


def test_an_order_without_answer_raises_one_warning(session, farms):
    _, node = farms["finca-uts"]
    command = scheduled_start(session, node)
    late = NOW + ORDER_TIMEOUT + timedelta(seconds=1)
    IrrigationService(session).expire_unanswered(late)
    service = AlertService(session)
    [alert] = service.raise_due(late)
    assert (alert.kind, alert.severity, alert.command_id) == (
        "irrigation_failed",
        "warning",
        command.command_id,
    )
    assert alert.title == "Nodo no recibió la orden de riego"
    assert "El 21 de nov. a las 9:00 a. m. se pidió un riego de 5 minutos." in alert.description
    assert service.raise_due(late + timedelta(seconds=5)) == []


def test_a_rejected_order_says_why_and_a_normal_end_raises_nothing(session, farms):
    _, node = farms["finca-uts"]
    irrigation = IrrigationService(session)
    rejected = scheduled_start(session, node)
    ack = CommandAck(
        command_id=rejected.command_id, status="rejected", detail="busy", received_at=NOW
    )
    irrigation.record_ack(node.id, ack)
    done = scheduled_start(session, node, NOW + timedelta(minutes=10))
    for status in ("accepted", "completed"):
        ack = CommandAck(
            command_id=done.command_id, status=status, received_at=NOW + timedelta(minutes=11)
        )
        irrigation.record_ack(node.id, ack)
    [alert] = AlertService(session).raise_due(NOW + timedelta(minutes=20))
    assert alert.command_id == rejected.command_id
    assert alert.description.endswith("Detalle que mandó el nodo: busy.")


def test_old_failures_do_not_flood_the_panel(session, farms):
    _, node = farms["finca-uts"]
    scheduled_start(session, node)
    IrrigationService(session).expire_unanswered(NOW + ORDER_TIMEOUT + timedelta(seconds=1))
    assert AlertService(session).raise_due(NOW + COMMAND_LOOKBACK + timedelta(minutes=5)) == []


def stored(session, farm, node, severity="critical", minutes=0):
    """Una alerta guardada a mano, para probar la lista y los estados sin generarla. Cada
    una en un nodo nuevo: un nodo solo puede tener una desconexión abierta."""
    at = NOW + timedelta(minutes=minutes)
    other = DeviceService(session).register_node(
        NodeCreate(
            farm_id=farm.id,
            plot_id=node.plot_id,
            mqtt_node_id=f"nodo-{uuid.uuid4().hex[:8]}",
            name="Nodo",
        )
    )
    alert = Alert(
        farm_id=farm.id,
        node_id=other.id,
        kind="node_offline",
        title="Nodo desconectado",
        description="Sin conexión.",
        severity=severity,
        created_at=at,
        updated_at=at,
    )
    session.add(alert)
    session.commit()
    return alert


def test_alerts_are_listed_new_first_then_most_severe(session, farms):
    uts, node = farms["finca-uts"]
    warning = stored(session, uts, node, "warning", minutes=1)
    old_critical = stored(session, uts, node, "critical")
    service = AlertService(session)
    listed = service.list_alerts([uts])
    assert [a.id for a in listed] == [old_critical.id, warning.id]
    service.update_status(old_critical.id, [uts], "seen", NOW + timedelta(minutes=5))
    assert [a.status for a in service.list_alerts([uts])] == ["new", "seen"]
    assert [a.status for a in service.list_alerts([uts], {"seen"})] == ["seen"]


def test_status_only_moves_forward(session, farms):
    uts, node = farms["finca-uts"]
    alert = stored(session, uts, node)
    service = AlertService(session)
    seen = service.update_status(alert.id, [uts], "seen", NOW + timedelta(minutes=1))
    assert (seen.status, seen.resolved_at) == ("seen", None)
    resolved = service.update_status(alert.id, [uts], "resolved", NOW + timedelta(minutes=2))
    assert (resolved.resolved_at, resolved.updated_at) == (NOW + timedelta(minutes=2),) * 2
    for status in ("new", "seen", "resolved"):
        with pytest.raises(AlertTransitionError):
            service.update_status(alert.id, [uts], status, NOW + timedelta(minutes=3))
    straight = stored(session, uts, node, minutes=4)
    assert service.update_status(straight.id, [uts], "resolved", NOW).status == "resolved"


def test_another_farm_does_not_see_nor_change_the_alert(session, farms):
    uts, node = farms["finca-uts"]
    other, _ = farms["finca-dos"]
    alert = stored(session, uts, node)
    service = AlertService(session)
    assert service.list_alerts([other]) == []
    with pytest.raises(AlertNotFoundError):
        service.update_status(alert.id, [other], "seen", NOW)


def test_two_processes_do_not_create_the_same_alert(session, farms):
    uts, node = farms["finca-uts"]
    disconnect(session, node)
    service = AlertService(session)
    [first] = service.raise_due(NOW + OFFLINE_GRACE)
    copy = Alert(
        farm_id=uts.id,
        node_id=node.id,
        kind="node_offline",
        title="copia",
        description="",
        severity="critical",
    )
    # Lo que pasaría si otro proceso revisó entre la consulta y el insert: el índice único
    # la frena y la sesión sigue usable.
    assert service.repository.add_once(copy) is False
    assert [a.id for a in service.list_alerts([uts])] == [first.id]


def test_default_rules_are_created_once_and_never_overwrite_a_tuned_one(session, farms):
    farm, _ = farms["finca-uts"]
    service = AlertService(session)
    # La finca ya ajustó su umbral de suelo seco: ese no se toca ni se duplica.
    tuned = service.add_rule(
        AlertRuleCreate(
            farm_id=farm.id,
            name="Suelo seco (calibrado)",
            metric_key="soil_moisture_pct",
            operator="<=",
            threshold_value=Decimal("38"),
            severity="critical",
        )
    )
    created = service.add_default_rules(farm.id)
    assert {rule.name for rule in created} == {d.name for d in DEFAULT_RULES} - {"Suelo seco"}
    assert service.add_default_rules(farm.id) == []
    rules = service.rules_of_farm(farm.id)
    assert len(rules) == len(DEFAULT_RULES)
    assert tuned in rules
    # Las de otra finca no aparecen.
    assert service.rules_of_farm(farms["finca-dos"][0].id) == []


def test_a_node_rule_must_belong_to_the_same_farm(session, farms):
    farm, _ = farms["finca-uts"]
    _, foreign_node = farms["finca-dos"]
    data = AlertRuleCreate(
        farm_id=farm.id,
        node_id=foreign_node.id,
        name="Suelo seco",
        metric_key="soil_moisture_pct",
        operator="<",
        threshold_value=Decimal("40"),
        severity="warning",
    )
    with pytest.raises(IntegrityError):
        AlertService(session).add_rule(data)


def test_a_threshold_alert_needs_its_rule_and_node(session, farms):
    farm, node = farms["finca-uts"]
    session.add(
        Alert(
            farm_id=farm.id, node_id=node.id, kind="threshold", title="Sin regla", severity="info"
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()


def only_thresholds(alerts):
    return [alert for alert in alerts if alert.kind == "threshold"]


def test_a_reading_past_a_rule_raises_one_alert_per_episode(session, farms):
    farm, node = farms["finca-uts"]
    service = AlertService(session)
    service.add_default_rules(farm.id)
    reading(session, node, NOW)
    [alert] = service.raise_due(NOW)
    assert (alert.kind, alert.severity, alert.title) == (
        "threshold",
        "warning",
        "Suelo seco en Nodo",
    )
    # Coma decimal y «≤», como el resto de la interfaz en español.
    assert "40,0 %" in alert.description and "21 de nov. a las 9:00 a. m." in alert.description
    assert "por debajo del límite de 45 %" in alert.description
    reading(session, node, NOW + timedelta(minutes=1), seq=1)
    assert service.raise_due(NOW + timedelta(minutes=1)) == []
    # Resolverla con el suelo todavía seco no la repite.
    service.update_status(alert.id, [farm], "resolved", NOW + timedelta(minutes=2))
    reading(session, node, NOW + timedelta(minutes=3), seq=2)
    assert service.raise_due(NOW + timedelta(minutes=3)) == []
    # Se riega, el suelo se recupera y vuelve a secarse: es otro episodio.
    reading(session, node, NOW + timedelta(minutes=4), seq=3, soil=Decimal("70.0"))
    assert service.raise_due(NOW + timedelta(minutes=4)) == []
    reading(session, node, NOW + timedelta(minutes=5), seq=4)
    assert len(service.raise_due(NOW + timedelta(minutes=5))) == 1


def test_the_reading_raises_its_threshold_alert_without_waiting_for_the_periodic_check(
    session, farms
):
    # RNF-04: la alerta se crea al guardar la lectura; la revisión periódica no la repite.
    farm, node = farms["finca-uts"]
    _, other = farms["finca-dos"]
    service = AlertService(session)
    service.add_default_rules(farm.id)
    disconnect(session, other, NOW - timedelta(minutes=5))
    reading(session, node, NOW)
    [alert] = service.raise_for_reading(node.id, NOW)
    # Solo revisa el umbral de ese nodo: la desconexión del otro la crea la revisión periódica.
    assert (alert.kind, alert.node_id) == ("threshold", node.id)
    assert only_thresholds(service.raise_due(NOW + timedelta(seconds=30))) == []
    assert service.raise_for_reading(node.id, NOW + timedelta(seconds=40)) == []


def test_the_periodic_check_reads_each_node_once_and_not_the_model_inputs(session, farms):
    # Supabase cobra el tráfico de salida: la revisión corre todo el día, así que no lee
    # `ai_models` ni `recommendations.inputs`, y lee la última lectura una vez por nodo.
    for _, node in farms.values():
        reading(session, node, NOW)
    statements: list[str] = []

    def keep(_conn, _cursor, statement, *_args) -> None:
        statements.append(statement)

    engine = session.get_bind()
    event.listen(engine, "before_cursor_execute", keep)
    try:
        AlertService(session).raise_due(NOW)
    finally:
        event.remove(engine, "before_cursor_execute", keep)
    assert not any("ai_models" in s or "recommendations.inputs" in s for s in statements)
    latest = [s for s in statements if s.lstrip().startswith("SELECT telemetry_readings.id")]
    assert len(latest) == len(farms)


def test_a_node_rule_replaces_the_farm_rule_and_other_farms_are_untouched(session, farms):
    farm, node = farms["finca-uts"]
    _, other_node = farms["finca-dos"]
    service = AlertService(session)
    service.add_default_rules(farm.id)
    service.add_rule(
        AlertRuleCreate(
            farm_id=farm.id,
            node_id=node.id,
            name="Suelo seco del lote arenoso",
            metric_key="soil_moisture_pct",
            operator="<=",
            threshold_value=Decimal("35"),
            severity="critical",
        )
    )
    reading(session, node, NOW)
    # finca-dos no tiene reglas: su nodo seco no avisa.
    reading(session, other_node, NOW)
    assert service.raise_due(NOW) == []
    reading(session, node, NOW + timedelta(minutes=1), seq=1, soil=Decimal("30.0"))
    [alert] = service.raise_due(NOW + timedelta(minutes=1))
    assert (alert.node_id, alert.severity) == (node.id, "critical")
    assert alert.title == "Suelo seco del lote arenoso en Nodo"


def test_old_readings_and_inactive_rules_raise_nothing(session, farms):
    farm, node = farms["finca-uts"]
    service = AlertService(session)
    service.add_default_rules(farm.id)
    reading(session, node, NOW)
    # Con 11 min sin datos solo avisa «sin datos», no la lectura vieja.
    late = service.raise_due(NOW + timedelta(minutes=11))
    assert [a.kind for a in late] == ["node_offline"] and only_thresholds(late) == []
    session.query(AlertRule).update({AlertRule.is_active: False})
    session.commit()
    reading(session, node, NOW + timedelta(minutes=12), seq=1)
    assert only_thresholds(service.raise_due(NOW + timedelta(minutes=12))) == []


def test_count_created_counts_alerts_of_the_nodes_in_the_period(session, farms):
    _, node = farms["finca-uts"]
    _, other = farms["finca-dos"]
    disconnect(session, node, NOW - timedelta(minutes=3))
    disconnect(session, other, NOW - timedelta(minutes=3))
    service = AlertService(session)
    assert len(service.raise_due(NOW)) == 2
    hour = timedelta(hours=1)
    assert service.count_created([node.id], NOW - hour, NOW + hour) == 1
    assert service.count_created([node.id, other.id], NOW - hour, NOW + hour) == 2
    assert service.count_created([node.id], NOW + hour, NOW + 2 * hour) == 0
    assert service.count_created([], NOW - hour, NOW + hour) == 0


def dry_soil_rule(service: AlertService, farm):
    return next(rule for rule in service.rules_of_farm(farm.id) if rule.name == "Suelo seco")


def test_a_lowered_threshold_stops_raising_the_alert(session, farms):
    # P-36: con el umbral de suelo seco en 30 %, una lectura de 40 % ya no alerta.
    farm, node = farms["finca-uts"]
    service = AlertService(session)
    service.add_default_rules(farm.id)
    rule = dry_soil_rule(service, farm)
    changed = service.update_rule(
        rule.id, [farm], AlertRuleUpdate(threshold_value=Decimal("30"), severity="critical")
    )
    assert (changed.threshold_value, changed.severity, changed.operator) == (30, "critical", "<=")
    reading(session, node, NOW)
    assert [alert.kind for alert in service.raise_due(NOW)] == []


def test_an_inactive_rule_raises_nothing(session, farms):
    farm, node = farms["finca-uts"]
    service = AlertService(session)
    service.add_default_rules(farm.id)
    service.update_rule(dry_soil_rule(service, farm).id, [farm], AlertRuleUpdate(is_active=False))
    reading(session, node, NOW)
    assert service.raise_due(NOW) == []


def test_a_rule_change_is_refused_without_touching_it(session, farms):
    farm, _ = farms["finca-uts"]
    other, _ = farms["finca-dos"]
    service = AlertService(session)
    service.add_default_rules(farm.id)
    rule = dry_soil_rule(service, farm)
    with pytest.raises(InvalidThresholdError, match="de 0 a 100"):
        service.update_rule(rule.id, [farm], AlertRuleUpdate(threshold_value=Decimal("120")))
    with pytest.raises(AlertRuleNotFoundError):
        service.update_rule(rule.id, [other], AlertRuleUpdate(is_active=False))
    with pytest.raises(AlertRuleNotFoundError):
        service.update_rule(uuid.uuid4(), [farm], AlertRuleUpdate(is_active=False))
    assert dry_soil_rule(service, farm) == rule


@pytest.mark.parametrize("fields", [{}, {"severity": None}, {"operator": ">"}])
def test_a_rule_update_must_change_something_valid(fields):
    with pytest.raises(ValidationError):
        AlertRuleUpdate(**fields)


def test_the_first_display_is_kept_and_other_farms_are_ignored(session, farms):
    # P-10: V5 se mide con la primera vez que una web mostró la alerta.
    uts, uts_node = farms["finca-uts"]
    dos, dos_node = farms["finca-dos"]
    disconnect(session, uts_node, NOW - timedelta(minutes=3))
    disconnect(session, dos_node, NOW - timedelta(minutes=3))
    service = AlertService(session)
    raised = {alert.farm_id: alert for alert in service.raise_due(NOW)}
    ids = [raised[uts.id].id, raised[dos.id].id, uuid.uuid4()]
    assert service.mark_displayed(ids, [uts], NOW + timedelta(seconds=4)) == 1
    assert service.mark_displayed(ids, [uts, dos], NOW + timedelta(seconds=9)) == 1
    shown = {alert.farm_id: alert.displayed_at for alert in service.list_alerts([uts, dos])}
    assert shown[uts.id].replace(tzinfo=UTC) == NOW + timedelta(seconds=4)
    assert shown[dos.id].replace(tzinfo=UTC) == NOW + timedelta(seconds=9)
    assert service.mark_displayed([], [uts], NOW) == 0
