"""Plantilla de router. Solo traduce HTTP ↔ casos de uso del núcleo: sin reglas de negocio.

Cada ruta lleva `summary` (el título en Swagger). Una ruta real pide `CurrentUser` o
`AdminUser` y documenta sus errores con `responses=errors(401, 403, ...)` de
`avonitor_api.openapi`; `tests/test_openapi.py` lo exige.
"""

from fastapi import APIRouter

from avonitor_api.deps import SessionDep
from avonitor_core.domains._template.schemas import ExampleCreate, ExampleRead
from avonitor_core.domains._template.service import ExampleService

router = APIRouter(prefix="/examples", tags=["examples"])


@router.get("", response_model=list[ExampleRead], summary="Listar ejemplos")
def list_examples(session: SessionDep):
    return ExampleService(session).list()


@router.post("", response_model=ExampleRead, status_code=201, summary="Crear un ejemplo")
def create_example(data: ExampleCreate, session: SessionDep):
    return ExampleService(session).create(data)
