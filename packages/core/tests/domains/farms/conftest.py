"""Figuras en metros para las pruebas del levantamiento de una finca."""

import math
from collections.abc import Callable

import pytest

# Una esquina en Piedecuesta; un grado de longitud mide 111,2 km × cos(latitud).
LON, LAT = -73.0498, 7.0811
M_LAT = 1 / 111_195.0
M_LON = 1 / (111_195.0 * math.cos(math.radians(LAT)))


def _at(east_m: float, north_m: float) -> list[float]:
    return [LON + east_m * M_LON, LAT + north_m * M_LAT]


@pytest.fixture
def square() -> Callable[..., dict]:
    """`square(lado_m, este_m, norte_m)`: un polígono cuadrado a esa distancia de la esquina."""

    def build(side_m: float, east_m: float = 0, north_m: float = 0) -> dict:
        corners = [(0, 0), (side_m, 0), (side_m, side_m), (0, side_m), (0, 0)]
        return {
            "type": "Polygon",
            "coordinates": [[_at(east_m + x, north_m + y) for x, y in corners]],
        }

    return build


@pytest.fixture
def line() -> Callable[..., dict]:
    """`line((este, norte), …)`: una línea por esos puntos, en metros desde la esquina."""
    return lambda *points: {"type": "LineString", "coordinates": [_at(x, y) for x, y in points]}


@pytest.fixture
def point() -> Callable[[float, float], dict]:
    """`point(este_m, norte_m)`: un punto a esa distancia de la esquina."""
    return lambda east_m, north_m: {"type": "Point", "coordinates": _at(east_m, north_m)}
