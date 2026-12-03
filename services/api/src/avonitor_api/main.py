from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

import avonitor_core.models  # noqa: F401  Registra las tablas de todos los dominios.
from avonitor_api import __version__
from avonitor_api.config import settings
from avonitor_api.errors import validation_error_without_input
from avonitor_api.openapi import DESCRIPTION, SWAGGER_UI_PARAMETERS, TAGS
from avonitor_api.routers import ROUTERS


def create_app() -> FastAPI:
    # Swagger UI en /docs y ReDoc en /redoc. Fuera de la ruta /api: nginx solo reenvía /api/*,
    # así que en el despliegue se ven en el puerto de la API, no desde la web pública.
    app = FastAPI(
        title="AvoNitor API",
        version=__version__,
        description=DESCRIPTION,
        openapi_tags=TAGS,
        swagger_ui_parameters=SWAGGER_UI_PARAMETERS,
    )
    app.add_exception_handler(RequestValidationError, validation_error_without_input)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for router in ROUTERS:
        app.include_router(router, prefix="/api/v1")
    return app


app = create_app()
