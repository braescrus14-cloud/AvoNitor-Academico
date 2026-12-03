"""Registra las tablas de todos los dominios en `Base.metadata`.

Los dominios declaran sus FK hacia otros dominios por nombre de tabla, sin importar sus
models. Para que SQLAlchemy resuelva esas FK (y Alembic vea todas las tablas), quien use
la base importa este módulo una vez: `migrations/env.py`, la API, el ingestor y las pruebas.
"""

from avonitor_core.domains.alerts import models as alerts_models
from avonitor_core.domains.auth import models as auth_models
from avonitor_core.domains.devices import models as devices_models
from avonitor_core.domains.farms import models as farms_models
from avonitor_core.domains.irrigation import models as irrigation_models
from avonitor_core.domains.reports import models as reports_models
from avonitor_core.domains.telemetry import models as telemetry_models
from avonitor_core.domains.water import models as water_models
from avonitor_core.domains.weather import models as weather_models

__all__ = [
    "alerts_models",
    "auth_models",
    "devices_models",
    "farms_models",
    "irrigation_models",
    "reports_models",
    "telemetry_models",
    "water_models",
    "weather_models",
]
