from contextlib import nullcontext
from decimal import Decimal

from avonitor_core.domains.irrigation import recommend_cli
from avonitor_core.domains.irrigation.schemas import AiModelCreate
from avonitor_core.domains.irrigation.service import IrrigationService
from avonitor_core.integrations import inference
from avonitor_core.integrations.inference import IrrigationPrediction, ModelUnavailableError


def register(session) -> None:
    data = AiModelCreate(
        name="irrigation",
        version="irrigation-0.2.0",
        algorithm="gradient_boosting",
        features=["soil_moisture_pct"],
        threshold=Decimal("0.21"),
    )
    IrrigationService(session).register_model(data)


def test_the_command_recommends_for_every_active_node(session, nodes, monkeypatch):
    monkeypatch.setattr(recommend_cli, "SessionLocal", lambda: nullcontext(session))
    monkeypatch.setattr(recommend_cli, "engine", session.get_bind())

    def predict(payload: dict, client=None) -> IrrigationPrediction:
        raise ModelUnavailableError("sin modelo")

    monkeypatch.setattr(inference, "predict_irrigation", predict)
    register(session)
    assert recommend_cli.main([]) == 0
    service = IrrigationService(session)
    assert all(service.latest_recommendation(node.id).trigger == "automatic" for node in nodes)


def test_the_command_exits_with_an_error_when_a_node_fails(session, nodes, monkeypatch):
    monkeypatch.setattr(recommend_cli, "SessionLocal", lambda: nullcontext(session))
    monkeypatch.setattr(recommend_cli, "engine", session.get_bind())

    def predict(payload: dict, client=None) -> IrrigationPrediction:
        raise RuntimeError("dato roto")

    monkeypatch.setattr(inference, "predict_irrigation", predict)
    register(session)
    assert recommend_cli.main([]) == 1


def test_a_second_copy_in_the_same_slot_does_not_repeat_the_analysis(session, nodes, monkeypatch):
    monkeypatch.setattr(recommend_cli, "SessionLocal", lambda: nullcontext(session))
    monkeypatch.setattr(recommend_cli, "engine", session.get_bind())

    def predict(payload: dict, client=None) -> IrrigationPrediction:
        raise ModelUnavailableError("sin modelo")

    monkeypatch.setattr(inference, "predict_irrigation", predict)
    register(session)
    assert recommend_cli.main([]) == 0
    service = IrrigationService(session)
    first = [service.latest_recommendation(node.id).id for node in nodes]
    assert recommend_cli.main([]) == 0
    assert [service.latest_recommendation(node.id).id for node in nodes] == first
