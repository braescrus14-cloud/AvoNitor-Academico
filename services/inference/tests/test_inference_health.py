from fastapi.testclient import TestClient

from avonitor_inference.main import create_app


def test_health_reports_missing_model():
    response = TestClient(create_app(None)).get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "irrigation_model": "sin modelo",
        "quality_model": "quality-0.1.1",
    }


def test_health_reports_the_loaded_model(client):
    assert client.get("/health").json() == {
        "status": "ok",
        "irrigation_model": "irrigation-prueba",
        "quality_model": "quality-0.1.1",
    }
