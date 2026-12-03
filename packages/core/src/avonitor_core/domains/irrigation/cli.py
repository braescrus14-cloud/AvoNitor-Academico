"""Comando para registrar un modelo exportado por `ml/` y dejarlo vigente:

    uv run --package avonitor-core avonitor-register-model \\
        ml/models/irrigation/irrigation-0.2.0/metadata.json

Lee `model_version`, `candidate`, `trained_at`, `features`, `test_metrics` y `threshold` del
`metadata.json`. No copia `model.joblib`: ese lo carga el servicio de inferencia.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

import avonitor_core.models  # noqa: F401  Registra las tablas de todos los dominios.
from avonitor_core.db import SessionLocal
from avonitor_core.domains.irrigation.schemas import AiModelCreate
from avonitor_core.domains.irrigation.service import (
    IRRIGATION_MODEL,
    DuplicateModelError,
    IrrigationService,
)


class ExportedModel(BaseModel):
    """Lo que el core usa de `metadata.json`; el resto (parámetros, CV) se queda en `ml/`."""

    model_version: str
    candidate: str
    trained_at: datetime | None = None
    features: list[str]
    test_metrics: dict[str, Any] | None = None
    threshold: float


def main(argv: list[str] | None = None) -> int:
    """Registra el modelo y devuelve el código de salida (0 si se registró)."""
    parser = argparse.ArgumentParser(description="Registra un modelo de ml/ en AvoNitor.")
    parser.add_argument("metadata", type=Path, help="Ruta al metadata.json exportado")
    parser.add_argument("--name", default=IRRIGATION_MODEL, help="Tarea del modelo")
    parser.add_argument(
        "--no-activate", action="store_true", help="Registrarlo sin dejarlo como vigente"
    )
    args = parser.parse_args(argv)
    try:
        exported = ExportedModel.model_validate(json.loads(args.metadata.read_text("utf-8")))
        data = AiModelCreate(
            name=args.name,
            version=exported.model_version,
            algorithm=exported.candidate,
            trained_at=exported.trained_at,
            features=exported.features,
            metrics=exported.test_metrics,
            threshold=exported.threshold,
        )
        with SessionLocal() as session:
            model = IrrigationService(session).register_model(data, activate=not args.no_activate)
    except (OSError, json.JSONDecodeError) as error:
        print(f"No se pudo leer {args.metadata}: {error}", file=sys.stderr)
        return 1
    except ValidationError as error:
        print(f"{args.metadata} no es un metadata.json válido:\n{error}", file=sys.stderr)
        return 1
    except DuplicateModelError as error:
        print(error, file=sys.stderr)
        return 1
    state = "vigente" if model.is_active else "registrado sin activar"
    print(f"Modelo {model.name} {model.version} {state} ({len(model.features)} features)")
    return 0


def run() -> None:
    sys.exit(main())
