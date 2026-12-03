"""La documentación de Swagger debe decir lo mismo que hace la API."""

import pytest

from avonitor_api.main import app

# Las únicas rutas que no piden token.
PUBLIC_PATHS = {"/api/v1/health", "/api/v1/auth/login"}


def operations() -> list[tuple[str, str, dict]]:
    schema = app.openapi()
    return [
        (path, method, operation)
        for path, methods in schema["paths"].items()
        for method, operation in methods.items()
    ]


def test_swagger_and_redoc_are_served(client):
    docs = client.get("/docs")
    assert docs.status_code == 200
    assert '"persistAuthorization": true' in docs.text
    assert client.get("/redoc").status_code == 200
    schema = client.get("/openapi.json").json()
    assert "Authorize" in schema["info"]["description"]
    tags = {tag["name"] for tag in schema["tags"]}
    used = {tag for _, _, operation in operations() for tag in operation["tags"]}
    assert used <= tags, f"Etiquetas sin descripción: {used - tags}"


@pytest.mark.parametrize(
    ("path", "method", "operation"),
    operations(),
    ids=[f"{method.upper()} {path}" for path, method, _ in operations()],
)
def test_every_route_has_a_summary_and_its_auth_errors(path, method, operation):
    assert operation.get("summary"), "Falta summary"
    responses = operation["responses"]
    if path in PUBLIC_PATHS:
        assert "security" not in operation
        return
    assert operation["security"] == [{"HTTPBearer": []}]
    assert "401" in responses, "Una ruta con token debe documentar el 401"
    assert "403" in responses or path.startswith("/api/v1/auth/")
    for code, response in responses.items():
        if code.startswith(("4", "5")) and code != "422":
            ref = response["content"]["application/json"]["schema"]["$ref"]
            assert ref.endswith("/ErrorDetail")
