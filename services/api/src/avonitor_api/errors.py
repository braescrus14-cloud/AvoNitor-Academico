"""Respuesta de los errores de validación (422): sin el valor enviado y con el motivo en español.

FastAPI devuelve por defecto `input` en cada error, y ahí iría en claro una contraseña
inválida. Se quita en todas las rutas: el campo (`loc`) y el motivo (`msg`) bastan.

`msg` llega de Pydantic en inglés («String should have at least 8 characters») y la web lo
muestra tal cual. Se reescribe en español con el nombre del campo delante; `type` y `loc`
no cambian, así que quien decida por el tipo de error sigue pudiendo hacerlo.
"""

from collections.abc import Mapping
from typing import Any

from fastapi import Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

# Motivo por tipo de error de Pydantic. `{...}` se llena con su `ctx`.
REASONS: dict[str, str] = {
    "missing": "es obligatorio",
    "string_too_short": "debe tener al menos {min_length} caracteres",
    "string_too_long": "puede tener máximo {max_length} caracteres",
    "string_pattern_mismatch": "no tiene el formato esperado",
    "string_type": "debe ser texto",
    "too_short": "debe tener al menos {min_length} elementos",
    "too_long": "puede tener máximo {max_length} elementos",
    "greater_than": "debe ser mayor que {gt}",
    "greater_than_equal": "debe ser mayor o igual a {ge}",
    "less_than": "debe ser menor que {lt}",
    "less_than_equal": "debe ser menor o igual a {le}",
    "int_parsing": "debe ser un número entero",
    "int_type": "debe ser un número entero",
    "int_from_float": "debe ser un número entero",
    "float_parsing": "debe ser un número",
    "float_type": "debe ser un número",
    "decimal_max_digits": "es un número demasiado largo",
    "decimal_whole_digits": "es un número demasiado grande",
    "decimal_max_places": "puede tener máximo {decimal_places} decimales",
    "bool_parsing": "debe ser sí o no",
    "bool_type": "debe ser sí o no",
    "datetime_parsing": "debe ser una fecha y hora válida",
    "datetime_from_date_parsing": "debe ser una fecha y hora válida",
    "datetime_type": "debe ser una fecha y hora válida",
    "date_parsing": "debe ser una fecha válida",
    "date_from_datetime_parsing": "debe ser una fecha válida",
    "uuid_parsing": "no es un identificador válido",
    "literal_error": "debe ser {expected}",
    "enum": "debe ser {expected}",
    "extra_forbidden": "no se esperaba este campo",
    "list_type": "debe ser una lista",
    "dict_type": "debe ser un objeto",
    "model_attributes_type": "debe ser un objeto",
    "json_invalid": "el cuerpo no es un JSON válido",
}
# Con mínimo 1, «al menos 1 caracteres» suena mal: se dice que no puede quedar vacío.
EMPTY_REASON = "no puede estar vacío"
EMPTY_TYPES = {"string_too_short", "too_short"}
EMAIL_REASON = "no es un correo válido"
# `too_short` y `too_long` valen para listas y para `SecretStr` (la contraseña): Pydantic los
# distingue en `ctx["field_type"]`. Fuera de una colección, el largo se cuenta en caracteres.
COLLECTION_TYPES = {"List", "Tuple", "Set", "Dictionary"}
TEXT_LENGTH_TYPES = {"too_short": "string_too_short", "too_long": "string_too_long"}
# Campos cuyo patrón tiene un nombre claro; los demás dicen «no tiene el formato esperado».
PATTERN_REASONS = {"email": EMAIL_REASON}
VALUE_ERROR_PREFIX = "Value error, "

# Nombre en pantalla de los campos que llenan las personas en la web. Un campo que no está
# aquí se nombra como en la API: así ningún error queda sin decir dónde ocurrió.
FIELD_LABELS: dict[str, str] = {
    "email": "Correo",
    "password": "Contraseña",
    "current_password": "Contraseña actual",
    "new_password": "Contraseña nueva",
    "name": "Nombre",
    "role": "Rol",
    "duration_s": "Duración",
    "max_duration_s": "Duración máxima",
    "automatic_mode": "Modo automático",
    "value": "Valor",
    "measured_at": "Fecha de la medición",
    "notes": "Notas",
    "node_id": "Nodo",
    "node_ids": "Nodos",
    "farm_ids": "Fincas",
    "is_active": "Activa",
    "severity": "Gravedad",
    "threshold_value": "Umbral",
    "title": "Título",
    "start": "Desde",
    "end": "Hasta",
    "from": "Desde",
    "to": "Hasta",
    "status": "Estado",
    "limit": "Límite",
    "id": "Identificador",
    "municipality": "Municipio",
    "latitude": "Latitud",
    "longitude": "Longitud",
    "plot": "Lote",
    "area_ha": "Área",
    "variety": "Variedad",
}
# Primer elemento de `loc` que dice de dónde vino el dato, no qué campo es.
SOURCES = {"body", "query", "path", "header", "cookie"}


def reason(error: Mapping[str, Any]) -> str:
    """Motivo en español de un error de Pydantic; si el tipo no se conoce, el original."""
    kind = error["type"]
    context = error.get("ctx") or {}
    if kind in TEXT_LENGTH_TYPES and context.get("field_type") not in COLLECTION_TYPES:
        kind = TEXT_LENGTH_TYPES[kind]
    if kind == "string_pattern_mismatch":
        names = [part for part in error.get("loc", ()) if isinstance(part, str)]
        if names and names[-1] in PATTERN_REASONS:
            return PATTERN_REASONS[names[-1]]
    if kind == "value_error":
        # EmailStr trae `reason` (en inglés); un validador propio trae su mensaje en `error`,
        # ya escrito en español en el core.
        if "reason" in context:
            return EMAIL_REASON
        # Sin `ctx` (un error relanzado con `include_context=False`) queda el prefijo.
        return str(context.get("error", str(error["msg"]).removeprefix(VALUE_ERROR_PREFIX)))
    if kind in EMPTY_TYPES and context.get("min_length") == 1:
        return EMPTY_REASON
    template = REASONS.get(kind)
    if template is None:
        return str(error["msg"])
    values = {key: str(value).replace("' or '", "' o '") for key, value in context.items()}
    try:
        return template.format_map(values)
    except KeyError:
        # Un error relanzado sin `ctx` no trae el límite: mejor el original que romper el 422.
        return str(error["msg"])


def field_label(location: tuple[Any, ...] | list[Any]) -> str | None:
    """Nombre del campo del error, o `None` si el error es del cuerpo entero."""
    names = [str(part) for part in location if not isinstance(part, int)]
    if names and names[0] in SOURCES:
        names = names[1:]
    if not names:
        return None
    return FIELD_LABELS.get(names[-1], names[-1])


def spanish_message(error: Mapping[str, Any]) -> str:
    """`Campo: motivo`, o solo el motivo si no hay campo."""
    label = field_label(error.get("loc", ()))
    text = reason(error)
    return text if label is None else f"{label}: {text}"


async def validation_error_without_input(
    _request: Request, error: RequestValidationError
) -> JSONResponse:
    """Igual al 422 de FastAPI, sin `input` y con `msg` en español."""
    details = [
        {**{k: v for k, v in item.items() if k != "input"}, "msg": spanish_message(item)}
        for item in error.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": jsonable_encoder(details)},
    )
