"""Geometría de los elementos de una finca (ADR 0012): validar GeoJSON y medirlo.

Funciones puras, sin base de datos. Las coordenadas van como en GeoJSON: `[longitud, latitud]`
en grados WGS84, la referencia del GPS del celular.

Para medir, cada figura se proyecta a un plano tangente en metros alrededor de su primer
punto (equirrectangular local). En una finca de unos cientos de metros el error es mucho menor
que el del GPS (3 a 10 m), y evita una biblioteca de geometría para un cálculo tan pequeño.

Lo que no tiene sentido como figura (un polígono que se cruza, sin cerrar, sin área) es un
error. Lo que puede ser solo el error del GPS (un lote que se sale unos metros del lindero o
pisa el de al lado) no lo es: `outside` y `overlaps` miden qué tan adentro o afuera queda el
borde de una figura, recorrido cada `EDGE_SAMPLE_M`, contra `SURVEY_TOLERANCE_M`, y quien
llama lo muestra como advertencia. Solo con los vértices no alcanza: dos lotes corridos 25 m
tienen las esquinas de uno justo sobre el borde del otro.
"""

import math
from collections.abc import Mapping, Sequence
from typing import Any

Position = tuple[float, float]
Point2D = tuple[float, float]

# Radio medio de la Tierra (IUGG), en metros.
EARTH_RADIUS_M = 6_371_008.8
# Tope de vértices por figura: un lindero caminado punto a punto tiene decenas; miles serían
# un error de captura o un archivo que no es de un levantamiento.
MAX_POSITIONS = 2000
# [PROVISIONAL] Margen para las advertencias: un punto fuera del lindero o dentro del lote
# vecino a menos de esto de su borde se toma como error del GPS, no como un cruce. Es la
# precisión típica del GPS de un celular a cielo abierto (ADR 0012).
SURVEY_TOLERANCE_M = 5.0
# Paso con el que se recorre un borde al medir cuánto se sale o se pisa: menor que el margen,
# para que un cruce de más de `SURVEY_TOLERANCE_M` siempre tenga un punto que lo muestre.
EDGE_SAMPLE_M = 2.0
# Área mínima de un polígono: menos que esto son puntos casi en línea, no un lote.
MIN_POLYGON_AREA_M2 = 1.0

GEOMETRY_TYPES = ("Point", "LineString", "Polygon")
SQUARE_METERS_PER_HECTARE = 10_000


class InvalidGeometryError(ValueError):
    """El GeoJSON no es una figura válida para un elemento de la finca."""


def validate(geometry: Mapping[str, Any]) -> dict[str, Any]:
    """Revisa un GeoJSON `Point`, `LineString` o `Polygon` y lo devuelve limpio (solo `type`
    y `coordinates`, con números `float`). Lanza `InvalidGeometryError` con el motivo."""
    kind = geometry.get("type")
    if kind not in GEOMETRY_TYPES:
        raise InvalidGeometryError(f"El tipo {kind!r} no es uno de {', '.join(GEOMETRY_TYPES)}")
    coordinates = geometry.get("coordinates")
    if kind == "Point":
        return {"type": kind, "coordinates": list(_position(coordinates))}
    if kind == "LineString":
        line = _positions(coordinates)
        if len(set(line)) < 2:
            raise InvalidGeometryError("Una línea necesita al menos dos puntos distintos")
        return {"type": kind, "coordinates": [list(p) for p in line]}
    rings = coordinates if isinstance(coordinates, list) else None
    if not rings:
        raise InvalidGeometryError("Un polígono necesita su contorno")
    if len(rings) > 1:
        raise InvalidGeometryError("El polígono no puede tener huecos: dibuje solo el contorno")
    ring = _ring(_positions(rings[0]))
    return {"type": kind, "coordinates": [[list(p) for p in ring]]}


def area_m2(polygon: Mapping[str, Any]) -> float:
    """Área del polígono en metros cuadrados."""
    return abs(_signed_area(_project(_outline(polygon))))


def area_ha(polygon: Mapping[str, Any]) -> float:
    """Área del polígono en hectáreas."""
    return area_m2(polygon) / SQUARE_METERS_PER_HECTARE


def length_m(geometry: Mapping[str, Any]) -> float:
    """Largo de una línea, o perímetro de un polígono, en metros. Un punto mide 0."""
    if geometry["type"] == "Point":
        return 0.0
    path = _outline(geometry) if geometry["type"] == "Polygon" else _line(geometry)
    return sum(distance_m(a, b) for a, b in zip(path, path[1:], strict=False))


def distance_m(a: Position, b: Position) -> float:
    """Distancia sobre la superficie entre dos posiciones `(lon, lat)` (haversine)."""
    lon1, lat1, lon2, lat2 = map(math.radians, (*a, *b))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(h))


def outside(geometry: Mapping[str, Any], polygon: Mapping[str, Any]) -> bool:
    """`True` si algún punto de `geometry` queda fuera de `polygon` a más de
    `SURVEY_TOLERANCE_M` de su borde."""
    outline = _outline(polygon)
    return any(
        not _inside(point, outline) and _distance_to_edge(point, outline) > SURVEY_TOLERANCE_M
        for point in _densify(_vertices(geometry))
    )


def overlaps(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    """`True` si dos polígonos se pisan más que el margen del GPS: algún punto del borde de uno
    queda dentro del otro a más de `SURVEY_TOLERANCE_M` de su borde."""
    first, second = _outline(a), _outline(b)
    return _deep_inside(_densify(first), second) or _deep_inside(_densify(second), first)


def _deep_inside(points: Sequence[Position], outline: Sequence[Position]) -> bool:
    return any(
        _inside(point, outline) and _distance_to_edge(point, outline) > SURVEY_TOLERANCE_M
        for point in points
    )


def _position(value: Any) -> Position:
    if not isinstance(value, list | tuple) or len(value) < 2:
        raise InvalidGeometryError("Cada punto es [longitud, latitud]")
    lon, lat = value[0], value[1]
    for number in (lon, lat):
        if isinstance(number, bool) or not isinstance(number, int | float):
            raise InvalidGeometryError("Cada punto es [longitud, latitud] con números")
        if not math.isfinite(number):
            raise InvalidGeometryError("Una coordenada no es un número finito")
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise InvalidGeometryError(f"El punto [{lon}, {lat}] está fuera del rango de la Tierra")
    return float(lon), float(lat)


def _positions(value: Any) -> list[Position]:
    if not isinstance(value, list) or not value:
        raise InvalidGeometryError("Faltan los puntos de la figura")
    if len(value) > MAX_POSITIONS:
        raise InvalidGeometryError(f"La figura pasa de {MAX_POSITIONS} puntos")
    return [_position(item) for item in value]


def _ring(ring: list[Position]) -> list[Position]:
    if ring[0] != ring[-1]:
        raise InvalidGeometryError("El contorno debe terminar en el mismo punto donde empieza")
    if len(set(ring)) < 3:
        raise InvalidGeometryError("Un polígono necesita al menos tres puntos distintos")
    flat = _project(ring)
    if _self_intersects(flat):
        raise InvalidGeometryError("El contorno se cruza consigo mismo")
    if abs(_signed_area(flat)) < MIN_POLYGON_AREA_M2:
        raise InvalidGeometryError("El polígono no tiene área: sus puntos están casi en línea")
    return ring


def _outline(polygon: Mapping[str, Any]) -> list[Position]:
    return [(p[0], p[1]) for p in polygon["coordinates"][0]]


def _line(line: Mapping[str, Any]) -> list[Position]:
    return [(p[0], p[1]) for p in line["coordinates"]]


def _vertices(geometry: Mapping[str, Any]) -> list[Position]:
    if geometry["type"] == "Point":
        lon, lat = geometry["coordinates"]
        return [(lon, lat)]
    return _outline(geometry) if geometry["type"] == "Polygon" else _line(geometry)


def _densify(path: Sequence[Position]) -> list[Position]:
    """Los puntos de `path` con puntos intermedios cada `EDGE_SAMPLE_M` en cada tramo."""
    if len(path) < 2:
        return list(path)
    dense: list[Position] = [path[0]]
    for start, end in zip(path, path[1:], strict=False):
        steps = max(1, math.ceil(distance_m(start, end) / EDGE_SAMPLE_M))
        dense += [
            (
                start[0] + (end[0] - start[0]) * step / steps,
                start[1] + (end[1] - start[1]) * step / steps,
            )
            for step in range(1, steps + 1)
        ]
    return dense


def _project(points: Sequence[Position], origin: Position | None = None) -> list[Point2D]:
    """Plano tangente en metros alrededor de `origin` (o del primer punto)."""
    lon0, lat0 = origin or points[0]
    scale = math.cos(math.radians(lat0))
    return [
        (
            EARTH_RADIUS_M * math.radians(lon - lon0) * scale,
            EARTH_RADIUS_M * math.radians(lat - lat0),
        )
        for lon, lat in points
    ]


def _signed_area(ring: Sequence[Point2D]) -> float:
    """Fórmula del área de Gauss (shoelace) sobre un anillo cerrado."""
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:], strict=False)) / 2


def _cross(o: Point2D, a: Point2D, b: Point2D) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _segments_cross(p1: Point2D, p2: Point2D, q1: Point2D, q2: Point2D) -> bool:
    """Los segmentos se cortan o se tocan."""
    d1, d2 = _cross(q1, q2, p1), _cross(q1, q2, p2)
    d3, d4 = _cross(p1, p2, q1), _cross(p1, p2, q2)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and 0 not in (d1, d2, d3, d4):
        return True
    return any(
        d == 0 and _on_segment(a, b, c)
        for d, a, b, c in ((d1, q1, q2, p1), (d2, q1, q2, p2), (d3, p1, p2, q1), (d4, p1, p2, q2))
    )


def _on_segment(a: Point2D, b: Point2D, c: Point2D) -> bool:
    return min(a[0], b[0]) <= c[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= c[1] <= max(a[1], b[1])


def _self_intersects(ring: Sequence[Point2D]) -> bool:
    edges = list(zip(ring, ring[1:], strict=False))
    count = len(edges)
    for i in range(count):
        for j in range(i + 1, count):
            # Las aristas vecinas comparten un vértice; la primera y la última también.
            if j == i + 1 or (i == 0 and j == count - 1):
                continue
            if _segments_cross(*edges[i], *edges[j]):
                return True
    return False


def _inside(point: Position, outline: Sequence[Position]) -> bool:
    """Punto en polígono por paridad de cruces (rayo hacia el este)."""
    x, y = _project([point], outline[0])[0]
    flat = _project(outline)
    inside = False
    for (x1, y1), (x2, y2) in zip(flat, flat[1:], strict=False):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def _distance_to_edge(point: Position, outline: Sequence[Position]) -> float:
    """Distancia en metros del punto al borde más cercano del polígono."""
    px, py = _project([point], outline[0])[0]
    flat = _project(outline)
    best = math.inf
    for (x1, y1), (x2, y2) in zip(flat, flat[1:], strict=False):
        dx, dy = x2 - x1, y2 - y1
        span = dx * dx + dy * dy
        t = 0.0 if span == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / span))
        best = min(best, math.hypot(px - (x1 + t * dx), py - (y1 + t * dy)))
    return best
