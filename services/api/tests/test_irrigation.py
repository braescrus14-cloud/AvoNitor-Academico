from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from avonitor_core.domains.devices.schemas import NodeCreate, NodeStatusUpdate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import PlotCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.irrigation.schemas import AiModelCreate, RecommendationCreate
from avonitor_core.domains.irrigation.service import IrrigationService
from avonitor_core.integrations import inference
from avonitor_core.integrations.inference import InferenceError

LATEST = "/api/v1/irrigation/recommendations/latest"
RUNS = "/api/v1/analysis/runs"
T0 = datetime(2026, 11, 19, 12, 0, tzinfo=UTC)
FEATURES = ["soil_moisture_pct", "precipitation_mm", "soil_moisture_change_6h_pct"]


@pytest.fixture
def analyzed(db, world):
    """`nodo-01` en línea en `finca-uts` con dos análisis; `nodo-09` en `finca-dos` con uno."""
    with db() as session:
        farms, devices = FarmService(session), DeviceService(session)
        nodes = {}
        for farm_id, node_id in (("finca-uts", "nodo-01"), ("finca-dos", "nodo-09")):
            farm = farms.get_farm(farm_id)
            plot = farms.add_plot(farm_id, PlotCreate(name="Lote"))
            nodes[node_id] = devices.register_node(
                NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id=node_id, name=node_id)
            )
        devices.update_status(nodes["nodo-01"].id, NodeStatusUpdate(online=True, received_at=T0))
        service = IrrigationService(session)
        model = service.register_model(
            AiModelCreate(
                name="irrigation",
                version="irrigation-0.2.0",
                algorithm="gradient_boosting",
                features=FEATURES,
                threshold=Decimal("0.21"),
            )
        )
        vector = {"soil_moisture_pct": 31.0, "precipitation_mm": 0.0}
        for node_id, minutes, model_id in (
            ("nodo-01", 0, None),
            ("nodo-01", 30, model.id),
            ("nodo-09", 10, model.id),
        ):
            with_model = model_id is not None
            service.record_recommendation(
                RecommendationCreate(
                    node_id=nodes[node_id].id,
                    model_id=model_id,
                    irrigation_recommended=with_model,
                    probability=0.64 if with_model else None,
                    inputs={**vector, "soil_moisture_change_6h_pct": -2.5}
                    if with_model
                    else vector,
                    trigger="automatic",
                    reason="El modelo recomienda regar."
                    if with_model
                    else "No se riega: sin modelo.",
                ),
                T0 + timedelta(minutes=minutes),
            )


def test_recommendations_need_a_session(client, analyzed):
    assert client.get(LATEST).status_code == 401
    assert client.post(RUNS).status_code == 401


def test_farmer_sees_the_latest_recommendation_of_own_nodes(client, analyzed, login):
    response = client.get(LATEST, headers=login("luis@finca.co"))
    assert response.status_code == 200
    [latest] = response.json()
    assert (latest["node_id"], latest["farm_id"], latest["model_version"]) == (
        "nodo-01",
        "finca-uts",
        "irrigation-0.2.0",
    )
    assert (latest["irrigation_recommended"], latest["probability"]) == (True, 0.64)
    assert latest["created_at"] == "2026-11-19T12:30:00Z"
    # Las seis del FDC: la de ventana se queda en el core y las que faltan van en null.
    assert latest["inputs"] == {
        "soil_moisture_pct": 31.0,
        "air_temperature_c": None,
        "air_humidity_pct": None,
        "light_detected": None,
        "precipitation_mm": 0.0,
        "precipitation_probability_pct": None,
    }


def test_another_farm_is_not_revealed(client, analyzed, login):
    headers = login("luis@finca.co")
    hidden = client.get(LATEST, params={"node_id": "nodo-09"}, headers=headers)
    other_farm = client.get(RUNS, params={"farm_id": "finca-dos"}, headers=headers)
    assert hidden.status_code == other_farm.status_code == 404
    assert client.post(RUNS, params={"farm_id": "finca-dos"}, headers=headers).status_code == 404


def test_admin_sees_every_node_and_the_runs_newest_first(client, analyzed, login):
    headers = login("ana@finca.co")
    assert {r["node_id"] for r in client.get(LATEST, headers=headers).json()} == {
        "nodo-01",
        "nodo-09",
    }
    runs = client.get(RUNS, params={"limit": 2}, headers=headers).json()
    assert [(r["node_id"], r["created_at"][11:16]) for r in runs] == [
        ("nodo-01", "12:30"),
        ("nodo-09", "12:10"),
    ]
    oldest = client.get(RUNS, params={"node_id": "nodo-01"}, headers=headers).json()[-1]
    assert (oldest["model_version"], oldest["probability"]) == (None, None)
    assert oldest["reason"] == "No se riega: sin modelo."


def test_running_the_analysis_stores_it_even_without_inference(
    client, analyzed, login, monkeypatch
):
    def predict(payload: dict, client=None):
        raise InferenceError("la inferencia no respondió a tiempo")

    monkeypatch.setattr(inference, "predict_irrigation", predict)
    response = client.post(RUNS, headers=login("luis@finca.co"))
    assert response.status_code == 201
    [run] = response.json()
    assert (run["node_id"], run["trigger"], run["irrigation_recommended"]) == (
        "nodo-01",
        "manual",
        False,
    )
    assert "no respondió a tiempo" in run["reason"]


def test_without_online_nodes_there_is_nothing_to_analyze(client, analyzed, login):
    response = client.post(RUNS, params={"farm_id": "finca-dos"}, headers=login("ana@finca.co"))
    assert response.status_code == 409


COMMANDS = "/api/v1/irrigation/commands"


def send(client, headers, node_id: str = "nodo-01", **body):
    return client.post(f"/api/v1/irrigation/nodes/{node_id}/commands", json=body, headers=headers)


def test_commands_need_a_session(client, analyzed):
    assert send(client, {}, action="stop").status_code == 401
    assert client.get(COMMANDS).status_code == 401


def test_farmer_turns_irrigation_on_and_it_waits_for_the_node(client, analyzed, login):
    headers = login("luis@finca.co")
    response = send(client, headers, action="start", duration_s=300)
    assert response.status_code == 202
    command = response.json()
    assert (command["node_id"], command["action"], command["duration_s"]) == (
        "nodo-01",
        "start",
        300,
    )
    assert (command["origin"], command["status"], command["requested_by"]) == (
        "manual",
        "pending",
        "Luis",
    )
    # Mientras riega no se encadena otro riego; apagar sí se puede.
    assert send(client, headers, action="start", duration_s=300).status_code == 409
    assert send(client, headers, action="stop").status_code == 202
    history = client.get(COMMANDS, params={"node_id": "nodo-01"}, headers=headers).json()
    assert [(c["action"], c["status"]) for c in history] == [
        ("stop", "pending"),
        ("start", "pending"),
    ]


@pytest.mark.parametrize(
    "body",
    [
        {"action": "start"},
        {"action": "start", "duration_s": 59},
        {"action": "start", "duration_s": 3601},
        {"action": "stop", "duration_s": 60},
        {"action": "start", "duration_s": 300, "origin": "automatic"},
        {"action": "open"},
    ],
    ids=[
        "sin-duracion",
        "menos-de-60",
        "mas-de-3600",
        "stop-con-duracion",
        "campo-extra",
        "accion",
    ],
)
def test_unsafe_orders_are_refused_with_the_reason(client, analyzed, login, body):
    response = send(client, login("luis@finca.co"), **body)
    assert response.status_code == 422
    assert response.json()["detail"]
    assert client.get(COMMANDS, headers=login("ana@finca.co")).json() == []


def test_an_order_for_a_disconnected_node_is_refused(client, analyzed, login):
    response = send(client, login("ana@finca.co"), "nodo-09", action="start", duration_s=300)
    assert response.status_code == 409
    assert "desconectado" in response.json()["detail"]


def test_orders_of_another_farm_are_not_revealed(client, analyzed, login):
    send(client, login("ana@finca.co"), action="stop")
    headers = login("luis@finca.co")
    assert send(client, headers, "nodo-09", action="stop").status_code == 404
    assert client.get(COMMANDS, params={"node_id": "nodo-09"}, headers=headers).status_code == 404
    hidden = client.get(COMMANDS, params={"farm_id": "finca-dos"}, headers=headers)
    assert hidden.status_code == 404
    # El admin ve la orden que dio; Luis la ve porque es de su finca, con el autor.
    [mine] = client.get(COMMANDS, headers=headers).json()
    assert (mine["node_id"], mine["requested_by"]) == ("nodo-01", "Ana")


def test_the_irrigation_status_follows_the_order(client, analyzed, login):
    headers = login("luis@finca.co")
    path = "/api/v1/irrigation/nodes/nodo-01"
    idle = client.get(path, headers=headers).json()
    assert (idle["node_id"], idle["online"], idle["valve_open"]) == ("nodo-01", True, False)
    assert (idle["automatic_mode"], idle["max_duration_s"], idle["active_command"]) == (
        False,
        3600,
        None,
    )
    assert idle["water_today_l"] == 0.0
    # Sin pronóstico guardado no hay aviso de lluvia (el veto lo prueba el core).
    assert (idle["rain_probability_pct"], idle["rain_blocks_irrigation"]) == (None, False)
    send(client, headers, action="start", duration_s=300)
    active = client.get(path, headers=headers).json()["active_command"]
    assert (active["status"], active["duration_s"], active["origin"]) == ("pending", 300, "manual")
    assert active["water_volume_l"] is None  # sin caudal nominal no se inventan litros
    hidden = client.get("/api/v1/irrigation/nodes/nodo-09", headers=headers)
    assert hidden.status_code == 404


def settings(client, headers, node_id: str = "nodo-01", **body):
    return client.patch(f"/api/v1/irrigation/nodes/{node_id}/settings", json=body, headers=headers)


def test_farmer_switches_automatic_mode_but_not_the_parameters(client, analyzed, login):
    headers = login("luis@finca.co")
    response = settings(client, headers, automatic_mode=True)
    assert response.status_code == 200
    assert response.json() == {
        "automatic_mode": True,
        "max_duration_s": 3600,
        "soil_moisture_trigger_pct": 45.0,
        "read_interval_s": 60,
        "nominal_flow_lpm": None,
    }
    refused = settings(client, headers, automatic_mode=False, max_duration_s=600)
    assert refused.status_code == 403
    assert "max_duration_s" in refused.json()["detail"]
    status_now = client.get("/api/v1/irrigation/nodes/nodo-01", headers=headers).json()
    assert (status_now["automatic_mode"], status_now["max_duration_s"]) == (True, 3600)


def test_admin_sets_the_parameters_within_their_ranges(client, analyzed, login):
    headers = login("ana@finca.co")
    response = settings(client, headers, "nodo-09", max_duration_s=600, nominal_flow_lpm=4.5)
    assert response.status_code == 200
    assert (response.json()["max_duration_s"], response.json()["nominal_flow_lpm"]) == (600, 4.5)
    assert settings(client, headers, read_interval_s=5).status_code == 422
    assert settings(client, headers, soil_moisture_trigger_pct=None).status_code == 422


def test_settings_of_another_farm_are_not_revealed(client, analyzed, login):
    response = settings(client, login("luis@finca.co"), "nodo-09", automatic_mode=True)
    assert response.status_code == 404


MODEL = "/api/v1/analysis/model"


def test_the_model_card_needs_a_session_and_an_active_model(client, world, login):
    assert client.get(MODEL).status_code == 401
    response = client.get(MODEL, headers=login("luis@finca.co"))
    assert response.status_code == 404
    assert "modelo de riego vigente" in response.json()["detail"]


def test_any_user_sees_the_model_card_with_its_metrics_and_targets(db, client, analyzed, login):
    with db() as session:
        IrrigationService(session).register_model(
            AiModelCreate(
                name="irrigation",
                version="irrigation-0.3.0",
                algorithm="random_forest",
                features=FEATURES,
                metrics={"accuracy": 0.86, "f1": 0.83},
                threshold=Decimal("0.4"),
            )
        )
    for email in ("luis@finca.co", "ana@finca.co"):
        card = client.get(MODEL, headers=login(email)).json()
        assert (card["model_version"], card["algorithm"]) == ("irrigation-0.3.0", "random_forest")
        assert card["features"] == FEATURES
        assert card["metrics"] == {"accuracy": 0.86, "f1": 0.83}
        assert card["targets"] == {"accuracy": 0.8, "f1": 0.8}
        assert card["schedule_minutes"] == 30
        # El último análisis programado fue hace días: no se inventa una próxima hora.
        assert card["next_run_at"] is None
