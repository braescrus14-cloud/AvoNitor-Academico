"""Servicio de inferencia de AvoNitor: sirve el modelo de riego exportado por `ml/` y el detector
de calidad de la lectura (`reading_quality.py`, ADR 0013)."""

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from avonitor_inference import __version__
from avonitor_inference.config import settings
from avonitor_inference.irrigation_model import ModelStatus, load_status, predict
from avonitor_inference.reading_quality import MODEL_VERSION as QUALITY_VERSION
from avonitor_inference.reading_quality_check import check
from avonitor_inference.schemas import (
    IrrigationPrediction,
    IrrigationPredictRequest,
    ReadingQualityRequest,
    ReadingQualityResult,
)

NO_MODEL = "sin modelo"


async def _validation_error(_: Request, error: RequestValidationError) -> JSONResponse:
    """422 con dónde y por qué falló la validación, sin repetir el valor recibido."""
    detail = [
        {"loc": list(item["loc"]), "msg": item["msg"], "type": item["type"]}
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": detail})


def create_app(irrigation_model_dir: Path | None) -> FastAPI:
    """Arma la aplicación y carga el modelo de riego de `irrigation_model_dir` al arrancar.

    Sin modelo, o con uno inválido, el servicio arranca igual: `/health` lo dice y la
    predicción responde 503 con el motivo.
    """
    app = FastAPI(title="AvoNitor Inference", version=__version__)
    app.add_exception_handler(RequestValidationError, _validation_error)
    status: ModelStatus = load_status(irrigation_model_dir)

    @app.get("/health")
    def health() -> dict[str, str]:
        """El servicio responde y qué sirve: el modelo de riego y el detector `quality`."""
        return {
            "status": "ok",
            "irrigation_model": status.model.version if status.model else NO_MODEL,
            "quality_model": QUALITY_VERSION,
        }

    @app.post(
        "/v1/irrigation/predict",
        response_model=IrrigationPrediction,
        responses={503: {"description": "No hay un modelo de riego cargado."}},
    )
    def predict_irrigation(request: IrrigationPredictRequest) -> IrrigationPrediction:
        """Recomendación de riego para la última hora de la serie horaria del nodo."""
        if status.model is None:
            raise HTTPException(
                status_code=503, detail=f"Modelo de riego no disponible: {status.reason}"
            )
        return predict(status.model, request)

    @app.post("/v1/reading-quality/check", response_model=ReadingQualityResult)
    def check_reading_quality(request: ReadingQualityRequest) -> ReadingQualityResult:
        """Qué está mal en las lecturas del nodo en la última hora de la serie: sonda pegada,
        suelta o saturada, saltos imposibles, LDR que no ve la luz o la ve de noche y sensor del
        aire sin responder. No necesita modelo cargado: siempre responde."""
        return check(request)

    return app


app = create_app(settings.irrigation_model_dir)
