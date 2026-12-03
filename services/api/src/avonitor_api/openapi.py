"""Documentación interactiva de la API: Swagger UI en `/docs` y ReDoc en `/redoc`.

Aquí está lo que FastAPI no saca del código: la portada, la descripción de cada etiqueta, la
forma de los errores y las opciones de Swagger UI. Cada ruta declara sus errores con
`errors(...)`, para que la documentación diga qué puede responder además del 200.
"""

from typing import Any

from pydantic import BaseModel, Field

DESCRIPTION = """
API REST de **AvoNitor**: monitoreo de cultivos de aguacate con nodos ESP32, clima de
Open-Meteo y recomendación de riego con IA. La consume la aplicación web.

## Cómo probarla aquí

1. Abra `POST /api/v1/auth/login`, pulse **Try it out** y envíe su correo y contraseña.
2. Copie el `access_token` de la respuesta.
3. Pulse **Authorize** (arriba a la derecha), pegue el token **sin** la palabra `Bearer` y
   confirme. Swagger lo envía en todas las peticiones y lo recuerda al recargar la página.

El token dura `API_TOKEN_TTL_MIN` minutos (8 h por defecto). Si vence, cualquier ruta responde
`401` y hay que volver a iniciar sesión.

## Convenciones

- Todas las rutas están bajo `/api/v1` y piden el token, salvo `/health` y `/auth/login`.
- Fechas en ISO 8601 y en **UTC**. Una hora sin zona se toma como UTC.
- Unidades del Sistema Internacional, con la unidad en el nombre: `soil_moisture_pct`,
  `air_temperature_c`, `precipitation_mm`.
- `node_id` y `farm_id` son los identificadores públicos (`nodo-01`, `finca-uts`), los mismos
  de los tópicos MQTT.
- Los errores responden `{"detail": "..."}`. Un `422` lista los campos inválidos y **nunca**
  repite el valor enviado, para no reflejar una contraseña.

## Roles y permisos

| Rol | Ve |
|---|---|
| `farmer` | Las fincas que tiene asignadas, sus nodos, lecturas, clima y riego |
| `admin` | Todas las fincas y además **Sistema**: usuarios, sensores y servicio climático |
| `technician` | Todas las fincas y, de **Sistema**, nodos, sensores, levantamiento y clima |

- `technician` es [PROVISIONAL]: no gestiona usuarios, fincas, lotes, bombas ni reglas.
- `403`: la ruta es de otro rol o el usuario todavía no cambió su contraseña temporal.
- `404`: lo que no existe y lo que es de otra finca responden igual, para no revelar que existe.
- Un usuario creado por un admin entra con una **contraseña temporal** y solo puede usar
  `GET /auth/me` y `POST /auth/password` hasta cambiarla.

Detalle de cada respuesta: `docs/diseno/datos-api.md` en el repositorio.
"""

TAGS: list[dict[str, Any]] = [
    {"name": "health", "description": "Estado del servicio. No pide token."},
    {
        "name": "auth",
        "description": "Inicio de sesión, usuario de la sesión y cambio de contraseña.",
    },
    {"name": "farms", "description": "Fincas que ve el usuario."},
    {
        "name": "devices",
        "description": "Nodos ESP32 con su conexión, señal, válvula y última lectura, y, para "
        "`admin` y `technician`, su alta y la salud de sus sensores (Sistema › Sensores).",
    },
    {
        "name": "telemetry",
        "description": "Lecturas de los nodos: las últimas crudas, el histórico por hora o día y "
        "las anotadas a mano (pH).",
    },
    {
        "name": "weather",
        "description": "Clima de la finca (Open-Meteo) y, para `admin` y `technician`, la salud "
        "del proveedor.",
    },
    {
        "name": "irrigation",
        "description": "Recomendaciones del modelo de riego y el análisis a demanda.",
    },
    {
        "name": "water",
        "description": "Bombas de riego, el agua que queda en su fuente (pozo o tanque) y los "
        "litros por día. Dar de alta y cambiar bombas es solo para `admin`.",
    },
    {
        "name": "alerts",
        "description": "Alertas de las fincas que ve el usuario (nodo desconectado, riego que "
        "terminó mal) y su seguimiento: vista y resuelta.",
    },
    {
        "name": "reports",
        "description": "Reportes de un periodo con el resumen de lecturas, riego, análisis y "
        "alertas de sus nodos.",
    },
    {
        "name": "datasets",
        "description": "Descarga en CSV, por nodo y periodo, de las lecturas, el clima y el riego "
        "hora por hora con las columnas que usa `ml/` (RF-22).",
    },
    {
        "name": "users",
        "description": "Sistema › Usuarios, solo para `admin`: crear con contraseña temporal, "
        "listar y quitar.",
    },
]

# Opciones de Swagger UI (https://swagger.io/docs/open-source-tools/swagger-ui/usage/configuration/).
SWAGGER_UI_PARAMETERS: dict[str, Any] = {
    "persistAuthorization": True,  # el token sigue puesto al recargar la página
    "displayRequestDuration": True,
    "docExpansion": "none",  # las etiquetas empiezan cerradas: se ve el índice completo
    "filter": True,
    "tryItOutEnabled": True,
}

# Descripción del botón Authorize.
BEARER_DESCRIPTION = (
    "Pegue el `access_token` de `POST /api/v1/auth/login`, sin la palabra `Bearer`."
)


class ErrorDetail(BaseModel):
    """Forma de todos los errores salvo el 422."""

    detail: str = Field(examples=["No existe el nodo 'nodo-99'"])


_ERROR_DESCRIPTIONS = {
    400: "Petición incompleta o ambigua: el mensaje dice qué falta.",
    401: "Credenciales inválidas en el login; en el resto, falta el token o está alterado o "
    "vencido, o el usuario ya no puede entrar.",
    403: "La ruta es de otro rol (`admin`, o `admin` y `technician`), o el usuario debe cambiar "
    "su contraseña temporal.",
    404: "No existe o es de una finca que el usuario no ve: las dos dan la misma respuesta.",
    409: "La operación choca con el estado actual: el mensaje dice con qué.",
    429: "Demasiados intentos fallidos: `Retry-After` dice cuántos segundos esperar.",
    502: "El proveedor externo respondió con error.",
    503: "No está disponible: un proveedor externo no responde o falta su configuración.",
}


def errors(*codes: int) -> dict[int | str, dict[str, Any]]:
    """Errores que documenta una ruta, con el modelo `{"detail": "..."}`."""
    return {
        code: {"model": ErrorDetail, "description": _ERROR_DESCRIPTIONS[code]} for code in codes
    }
