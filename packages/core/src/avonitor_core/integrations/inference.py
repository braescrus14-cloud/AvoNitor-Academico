"""Cliente del servicio de inferencia: `POST {INFERENCE_URL}/v1/irrigation/predict` y
`POST {INFERENCE_URL}/v1/reading-quality/check`.

El core envía la serie horaria del nodo (`domains/irrigation/inputs.py`). La predicción
devuelve la probabilidad del modelo vigente con el vector de features que calculó; la revisión
de calidad, qué está mal en las lecturas de la última hora (ADR 0013). Una sola consulta, sin
reintentos: si falla, el core guarda la recomendación sin modelo y no se riega (tarjeta
«Inferencia del modelo y recomendación de riego»), o sin revisión de calidad; la siguiente
corrida programada vuelve a intentarlo.
"""

from typing import Any, Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

from avonitor_core.config import settings

PREDICT_PATH = "/v1/irrigation/predict"
QUALITY_PATH = "/v1/reading-quality/check"
# Predecir con 721 horas tarda milisegundos. Más de 5 s es una inferencia caída, y la
# recomendación de todos los nodos corre en serie, así que no se puede esperar mucho por uno.
TIMEOUT = httpx.Timeout(5.0, connect=2.0)
# Lo que se guarda del error en `recommendations.reason`.
MAX_DETAIL_CHARS = 200


class InferenceError(RuntimeError):
    """La inferencia no respondió, respondió con error o con un formato inesperado."""


class ModelUnavailableError(InferenceError):
    """La inferencia respondió 503: no tiene un modelo cargado."""


class IrrigationPrediction(BaseModel):
    """Respuesta 200 de la inferencia. `features` trae `None` en las features sin dato."""

    model_version: str = Field(min_length=1)
    irrigation_recommended: bool
    probability: float = Field(ge=0, le=1)
    threshold: float = Field(ge=0, le=1)
    features: dict[str, float | None]


class QualityFinding(BaseModel):
    """Una revisión del detector `quality` que se cumple, con los números en que se basa."""

    check: str = Field(min_length=1, max_length=40)
    severity: Literal["info", "warning"]
    evidence: dict[str, float]


class QualityCheck(BaseModel):
    """Respuesta 200 de `POST /v1/reading-quality/check`."""

    model_version: str = Field(min_length=1)
    findings: list[QualityFinding]


def _post[Response: BaseModel](
    path: str, payload: dict[str, Any], schema: type[Response], client: httpx.Client | None
) -> Response:
    url = f"{settings.inference_url.rstrip('/')}{path}"
    try:
        if client is None:
            with httpx.Client(timeout=TIMEOUT) as own_client:
                response = own_client.post(url, json=payload)
        else:
            response = client.post(url, json=payload)
    except httpx.TimeoutException as error:
        raise InferenceError("la inferencia no respondió a tiempo") from error
    except httpx.HTTPError as error:
        raise InferenceError(_short(f"no se pudo consultar la inferencia: {error!r}")) from error
    if response.status_code == httpx.codes.SERVICE_UNAVAILABLE:
        raise ModelUnavailableError("la inferencia no tiene un modelo cargado")
    if response.is_error:
        raise InferenceError(
            _short(f"la inferencia respondió {response.status_code}: {response.text}")
        )
    try:
        return schema.model_validate_json(response.content)
    except ValidationError as error:
        raise InferenceError(
            _short(f"respuesta inesperada de la inferencia: {error.errors()[0]['msg']}")
        ) from error


def predict_irrigation(
    payload: dict[str, Any], client: httpx.Client | None = None
) -> IrrigationPrediction:
    """Pide la predicción de riego para `{"variety", "hours"}`. Lanza `InferenceError`.

    `client` existe para las pruebas: sin él se abre uno con `TIMEOUT`.
    """
    return _post(PREDICT_PATH, payload, IrrigationPrediction, client)


def check_reading_quality(
    payload: dict[str, Any], client: httpx.Client | None = None
) -> QualityCheck:
    """Pide la revisión de calidad de la lectura para `{"hours"}`. Lanza `InferenceError`."""
    return _post(QUALITY_PATH, payload, QualityCheck, client)


def _short(detail: str) -> str:
    return detail[:MAX_DETAIL_CHARS]
