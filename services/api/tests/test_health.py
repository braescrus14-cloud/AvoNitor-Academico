from avonitor_api.config import settings


def test_health_returns_ok(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_tells_the_build_of_the_image(client, monkeypatch):
    monkeypatch.setattr(settings, "api_build", "4de77be")
    assert client.get("/api/v1/health").json()["build"] == "4de77be"
