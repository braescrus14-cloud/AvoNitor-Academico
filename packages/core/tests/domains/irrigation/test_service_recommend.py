from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from avonitor_core.domains.devices.schemas import NodeStatusUpdate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.irrigation.models import IrrigationNodeSettings
from avonitor_core.domains.irrigation.schemas import AiModelCreate, AiModelRead
from avonitor_core.domains.irrigation.service import IrrigationService
from avonitor_core.domains.telemetry.schemas import TelemetryReadingCreate
from avonitor_core.domains.telemetry.service import TelemetryService
from avonitor_core.integrations.inference import (
    InferenceError,
    IrrigationPrediction,
    ModelUnavailableError,
    QualityCheck,
    QualityFinding,
)

H = datetime(2026, 11, 19, 14, 0, tzinfo=UTC)
NOW = H + timedelta(minutes=10)
VERSION = "irrigation-0.2.0"
FEATURES = ["soil_moisture_pct", "air_temperature_c", "variety_cold_block_c"]


def prediction(probability: float) -> IrrigationPrediction:
    return IrrigationPrediction(
        model_version=VERSION,
        irrigation_recommended=probability >= 0.21,
        probability=probability,
        threshold=0.21,
        features={
            "soil_moisture_pct": 30.0,
            "air_temperature_c": 19.0,
            "variety_cold_block_c": 2.0,
        },
    )


@pytest.fixture
def reporting_node(session, node):
    telemetry = TelemetryService(session)
    for seq, minutes in enumerate((-40, -10)):
        moment = H + timedelta(minutes=minutes)
        telemetry.record_reading(
            TelemetryReadingCreate(
                node_id=node.id,
                observed_at=moment,
                received_at=moment,
                seq=seq,
                schema_version="telemetry.v2",
                soil_moisture_pct=Decimal("30.0"),
                air_temperature_c=Decimal("19.0"),
            )
        )
    return node


def register(session) -> AiModelRead:
    data = AiModelCreate(
        name="irrigation",
        version=VERSION,
        algorithm="gradient_boosting",
        features=FEATURES,
        threshold=Decimal("0.21"),
    )
    return IrrigationService(session).register_model(data)


def test_the_recommendation_is_stored_with_the_full_vector(session, reporting_node):
    register(session)
    sent = []

    def predict(payload: dict) -> IrrigationPrediction:
        sent.append(payload)
        return prediction(0.83)

    stored = IrrigationService(session, predict).recommend(reporting_node.id, NOW, "manual")
    assert len(sent[0]["hours"]) == 721 and sent[0]["variety"] is None
    assert sent[0]["hours"][-1]["hour"] == "2026-11-19T14:00:00Z"
    assert sent[0]["hours"][-1]["soil_moisture_pct"] == 30.0
    latest = IrrigationService(session).latest_recommendation(reporting_node.id)
    assert latest == stored
    assert (latest.model_version, latest.probability, latest.trigger) == (
        VERSION,
        0.83,
        "manual",
    )
    assert latest.irrigation_recommended and latest.inputs == prediction(0.83).features


@pytest.mark.parametrize("failure", [ModelUnavailableError("sin modelo"), InferenceError("caída")])
def test_a_failed_inference_is_stored_without_model(session, reporting_node, failure):
    register(session)

    def predict(payload: dict) -> IrrigationPrediction:
        raise failure

    stored = IrrigationService(session, predict).recommend(reporting_node.id, NOW, "automatic")
    assert (stored.model_id, stored.irrigation_recommended) == (None, False)
    assert str(failure) in stored.reason


def test_without_an_active_model_the_inference_is_not_asked(session, reporting_node):
    def predict(payload: dict) -> IrrigationPrediction:
        raise AssertionError("no debía consultarse")

    stored = IrrigationService(session, predict).recommend(reporting_node.id, NOW, "automatic")
    assert stored.model_id is None and "modelo de riego vigente" in stored.reason


def test_one_failing_node_does_not_stop_the_others(session, nodes):
    register(session)
    calls = []

    def predict(payload: dict) -> IrrigationPrediction:
        calls.append(payload)
        if len(calls) == 1:
            raise RuntimeError("dato roto")
        return prediction(0.5)

    batch = IrrigationService(session, predict).recommend_nodes(nodes, NOW, "automatic")
    assert batch.failed == [nodes[0].id]
    assert [r.node_id for r in batch.recommendations] == [nodes[1].id]


def test_recommendations_are_listed_newest_first_and_the_latest_by_node(session, nodes):
    register(session)
    service = IrrigationService(session, lambda payload: prediction(0.5))
    for minutes in (0, 5):
        service.recommend_nodes(nodes, NOW + timedelta(minutes=minutes), "automatic")
    listed = service.recommendations([nodes[0].id], limit=5)
    assert [r.created_at for r in listed] == [NOW + timedelta(minutes=5), NOW]
    assert len(service.recommendations([n.id for n in nodes], limit=3)) == 3
    assert service.recommendations([], limit=3) == []
    latest = service.latest_recommendations([n.id for n in nodes])
    assert {(r.node_id, r.created_at) for r in latest} == {
        (n.id, NOW + timedelta(minutes=5)) for n in nodes
    }


def automatic_node(session, node, **settings):
    """El nodo en línea, con una lectura de hace 1 min y el modo automático encendido."""
    TelemetryService(session).record_reading(
        TelemetryReadingCreate(
            node_id=node.id,
            observed_at=NOW - timedelta(minutes=1),
            received_at=NOW - timedelta(minutes=1),
            seq=2,
            schema_version="telemetry.v2",
            soil_moisture_pct=Decimal("30.0"),
            air_temperature_c=Decimal("19.0"),
        )
    )
    DeviceService(session).update_status(node.id, NodeStatusUpdate(online=True, received_at=NOW))
    session.add(IrrigationNodeSettings(node_id=node.id, automatic_mode=True, **settings))
    session.commit()
    return node


def test_the_scheduled_run_irrigates_a_dry_node_in_automatic_mode(session, reporting_node):
    register(session)
    automatic_node(session, reporting_node, max_duration_s=300)
    service = IrrigationService(session, lambda payload: prediction(0.83))
    batch = service.recommend_active_nodes(NOW)
    [command] = batch.commands
    [done] = [r for r in batch.recommendations if r.node_id == reporting_node.id]
    assert (command.node_id, command.action, command.origin, command.status) == (
        reporting_node.id,
        "start",
        "automatic",
        "pending",
    )
    # Nunca más que el máximo del nodo, y queda atada a la recomendación que la pidió.
    assert (command.duration_s, command.recommendation_id) == (300, done.id)
    # Mientras riega, el siguiente análisis no encadena otro riego.
    assert service.recommend_active_nodes(NOW + timedelta(minutes=2)).commands == []


def test_without_automatic_mode_or_with_a_manual_analysis_it_only_recommends(
    session, reporting_node
):
    register(session)
    automatic_node(session, reporting_node)
    service = IrrigationService(session, lambda payload: prediction(0.83))
    # El análisis a demanda (POST /analysis/runs) no riega solo.
    service.recommend_nodes([reporting_node], NOW, "manual")
    assert service.command_history([reporting_node.id], limit=5) == []
    session.get(IrrigationNodeSettings, reporting_node.id).automatic_mode = False
    session.commit()
    assert service.recommend_active_nodes(NOW).commands == []


def test_a_disconnected_node_is_not_irrigated_automatically(session, reporting_node):
    register(session)
    automatic_node(session, reporting_node)
    DeviceService(session).update_status(
        reporting_node.id, NodeStatusUpdate(online=False, received_at=NOW)
    )
    service = IrrigationService(session, lambda payload: prediction(0.83))
    assert service.recommend_active_nodes(NOW).commands == []


def test_each_recommendation_keeps_the_quality_check_of_the_last_72_hours(session, reporting_node):
    register(session)
    sent = []

    def check(payload: dict) -> QualityCheck:
        sent.append(payload)
        return QualityCheck(
            model_version="quality-0.1.0",
            findings=[
                QualityFinding(
                    check="soil_stuck",
                    severity="warning",
                    evidence={"hours": 8.0, "soil_moisture_pct": 30.0},
                )
            ],
        )

    service = IrrigationService(session, lambda payload: prediction(0.5), check)
    stored = service.recommend(reporting_node.id, NOW, "automatic")
    # La misma serie del modelo de riego, recortada a las últimas 72 h.
    assert len(sent[0]["hours"]) == 72 and "variety" not in sent[0]
    assert sent[0]["hours"][-1]["hour"] == "2026-11-19T14:00:00Z"
    latest = IrrigationService(session).latest_recommendation(reporting_node.id)
    assert latest == stored
    assert latest.quality.model_version == "quality-0.1.0"
    assert [item.check for item in latest.quality.findings] == ["soil_stuck"]


def test_without_the_quality_check_the_recommendation_is_kept_the_same(session, reporting_node):
    register(session)

    def check(payload: dict) -> QualityCheck:
        raise InferenceError("caída")

    service = IrrigationService(session, lambda payload: prediction(0.83), check)
    stored = service.recommend(reporting_node.id, NOW, "automatic")
    assert stored.quality is None
    assert stored.irrigation_recommended and stored.probability == 0.83


def test_the_scheduled_run_adjusts_a_probe_stuck_at_100_before_recommending(session, node):
    """ADR 0015: el suelo regado leía 100 % pegado; la corrida baja el punto mojado y la
    recomendación ya ve el porcentaje corregido."""
    telemetry = TelemetryService(session)
    for minute in range(90):
        telemetry.record_reading(
            TelemetryReadingCreate(
                node_id=node.id,
                observed_at=H - timedelta(minutes=minute),
                received_at=H - timedelta(minutes=minute),
                seq=minute,
                schema_version="telemetry.v2",
                soil_adc_raw=1200 if minute < 30 else 1500,
                soil_moisture_pct=Decimal(100),
            )
        )
    register(session)
    sent = []
    service = IrrigationService(session, lambda payload: sent.append(payload) or prediction(0.1))
    service.recommend_active_nodes(NOW)
    assert telemetry.calibration.calibration(node.id).source == "auto"
    assert sent[0]["hours"][-1]["soil_moisture_pct"] < 100
