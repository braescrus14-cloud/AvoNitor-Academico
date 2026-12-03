"""Reglas de los elementos del levantamiento de una finca (ADR 0012).

Qué forma tiene cada tipo, qué propiedades se aceptan, qué se mide y qué se advierte. Funciones
puras: el servicio junta los elementos de la finca y aquí se decide.
"""

import math
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from . import geometry

# Tipos de elemento y la figura de cada uno. `landmark` (casa, camino, quebrada, roca) puede ser
# cualquiera.
GEOMETRY_BY_KIND: dict[str, tuple[str, ...]] = {
    "boundary": ("Polygon",),
    "plot": ("Polygon",),
    "water_source": ("Point",),
    "main_line": ("LineString",),
    "lateral_line": ("LineString",),
    "valve": ("Point",),
    "tree_row": ("LineString",),
    "tree": ("Point",),
    "node_site": ("Point",),
    "landmark": ("Point", "LineString", "Polygon"),
}
FEATURE_KINDS = tuple(GEOMETRY_BY_KIND)

# Propiedades con número y su rango [PROVISIONAL], amplios a propósito para no rechazar una
# finca real: el mapa estimado de hoy siembra cada 7 m (`apps/web/src/lib/farmLayout.js`) y
# el marco real de cada finca está [POR CONFIRMAR] con el agrónomo.
NUMERIC_PROPERTIES: dict[str, tuple[float, float]] = {
    "spacing_m": (0.5, 50.0),
    "diameter_mm": (4.0, 500.0),
    "flow_lph": (0.1, 100_000.0),
}
# Tope de propiedades libres por elemento y de su texto: son notas, no documentos.
MAX_PROPERTIES = 20
MAX_PROPERTY_TEXT = 200
# Unidades del área que se guarda en `plots.area_ha` (NUMERIC(10,2)).
AREA_DECIMALS = 2
MIN_STORED_AREA_HA = 0.01


class InvalidFeatureError(ValueError):
    """El elemento no tiene la forma o las propiedades de su tipo."""


@dataclass(frozen=True)
class Placed:
    """Un elemento ya guardado, como lo necesitan las advertencias."""

    id: uuid.UUID
    kind: str
    plot_id: uuid.UUID | None
    geometry: Mapping[str, Any]


@dataclass(frozen=True)
class Measures:
    """Lo que se calcula de la figura. `None` si no aplica a su tipo."""

    area_ha: float | None
    length_m: float | None
    tree_count: int | None


def validate_feature(
    kind: str, shape: Mapping[str, Any], properties: Mapping[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Revisa la figura y las propiedades de un elemento de tipo `kind` y las devuelve limpias.
    Lanza `InvalidFeatureError` (también si la figura no es válida)."""
    if kind not in GEOMETRY_BY_KIND:
        raise InvalidFeatureError(f"El tipo {kind!r} no es uno de {', '.join(FEATURE_KINDS)}")
    try:
        clean = geometry.validate(shape)
    except geometry.InvalidGeometryError as error:
        raise InvalidFeatureError(str(error)) from error
    allowed = GEOMETRY_BY_KIND[kind]
    if clean["type"] not in allowed:
        raise InvalidFeatureError(
            f"Un elemento {kind!r} se marca como {' o '.join(allowed)}, no como {clean['type']}"
        )
    return clean, _properties(properties)


def measures(kind: str, shape: Mapping[str, Any], properties: Mapping[str, Any]) -> Measures:
    """Área de los polígonos, largo de las líneas (perímetro en un polígono) y, en una hilera
    con `spacing_m`, cuántos árboles caben: uno en cada punta y uno cada `spacing_m`."""
    kind_of_shape = shape["type"]
    area = geometry.area_ha(shape) if kind_of_shape == "Polygon" else None
    length = geometry.length_m(shape) if kind_of_shape != "Point" else None
    trees = None
    spacing = properties.get("spacing_m")
    if kind == "tree_row" and length is not None and spacing:
        trees = math.floor(length / spacing) + 1
    return Measures(area_ha=area, length_m=length, tree_count=trees)


def stored_area_ha(shape: Mapping[str, Any]) -> float:
    """El área del contorno de un lote como se guarda en `plots.area_ha` (2 decimales, al
    menos 0,01 ha para que cumpla `area_ha > 0`)."""
    return max(round(geometry.area_ha(shape), AREA_DECIMALS), MIN_STORED_AREA_HA)


def warnings_for(
    feature: Placed, others: Sequence[Placed], plot_names: Mapping[uuid.UUID, str]
) -> list[str]:
    """Lo que puede ser un error de captura, en palabras: algo fuera del lindero o de su lote,
    o un lote que pisa a otro. No impide guardar: puede ser el error del GPS."""
    boundary = next((o for o in others if o.kind == "boundary" and o.id != feature.id), None)
    outlines = {o.plot_id: o for o in others if o.kind == "plot" and o.id != feature.id}
    notes: list[str] = []
    if feature.kind == "boundary":
        notes += [
            f"El lote {plot_names.get(plot_id, '')} se sale del lindero"
            for plot_id, outline in outlines.items()
            if geometry.outside(outline.geometry, feature.geometry)
        ]
        return notes
    if boundary is not None and geometry.outside(feature.geometry, boundary.geometry):
        notes.append("Se sale del lindero de la finca")
    if feature.kind == "plot":
        notes += [
            f"Pisa el lote {plot_names.get(plot_id, '')}"
            for plot_id, outline in outlines.items()
            if plot_id != feature.plot_id and geometry.overlaps(feature.geometry, outline.geometry)
        ]
        return notes
    own = outlines.get(feature.plot_id) if feature.plot_id is not None else None
    if own is not None and geometry.outside(feature.geometry, own.geometry):
        notes.append(f"Se sale del lote {plot_names.get(feature.plot_id, '')}")
    return notes


def _properties(properties: Mapping[str, Any]) -> dict[str, Any]:
    if len(properties) > MAX_PROPERTIES:
        raise InvalidFeatureError(f"Un elemento lleva hasta {MAX_PROPERTIES} propiedades")
    clean: dict[str, Any] = {}
    for key, value in properties.items():
        if not isinstance(key, str) or not 0 < len(key) <= 40:
            raise InvalidFeatureError("El nombre de una propiedad es un texto de hasta 40 letras")
        if key in NUMERIC_PROPERTIES:
            clean[key] = _number(key, value)
        elif _plain(value):
            clean[key] = value
        else:
            raise InvalidFeatureError(
                f"La propiedad {key!r} debe ser un número, sí/no o un texto de hasta "
                f"{MAX_PROPERTY_TEXT} letras"
            )
    return clean


def _plain(value: Any) -> bool:
    """Sí/no, un número finito, un texto corto o nada."""
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, str):
        return len(value) <= MAX_PROPERTY_TEXT
    return value is None or isinstance(value, bool | int)


def _number(key: str, value: Any) -> float:
    low, high = NUMERIC_PROPERTIES[key]
    if isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value):
        raise InvalidFeatureError(f"La propiedad {key!r} es un número")
    if not low <= value <= high:
        raise InvalidFeatureError(f"La propiedad {key!r} va de {low:g} a {high:g}")
    return float(value)
