import math

import pytest

from avonitor_core.domains.farms import geometry
from avonitor_core.domains.farms.geometry import InvalidGeometryError

# Una esquina en Piedecuesta. A esta latitud, 100 m son ~0,000899° de latitud y ~0,000906° de
# longitud (un grado de longitud mide 111,2 km × cos 7,08°).
LON, LAT = -73.0498, 7.0811
M_LAT = 1 / 111_195.0
M_LON = 1 / (111_195.0 * math.cos(math.radians(LAT)))


def at(east_m: float, north_m: float) -> list[float]:
    """La posición a `east_m` y `north_m` metros de la esquina."""
    return [LON + east_m * M_LON, LAT + north_m * M_LAT]


def square(side_m: float, east_m: float = 0, north_m: float = 0) -> dict:
    corners = [(0, 0), (side_m, 0), (side_m, side_m), (0, side_m), (0, 0)]
    return {
        "type": "Polygon",
        "coordinates": [[at(east_m + x, north_m + y) for x, y in corners]],
    }


def point(east_m: float, north_m: float) -> dict:
    return {"type": "Point", "coordinates": at(east_m, north_m)}


def test_a_square_of_100_m_is_one_hectare_with_400_m_around():
    lot = geometry.validate(square(100))
    assert geometry.area_m2(lot) == pytest.approx(10_000, rel=0.005)
    assert geometry.area_ha(lot) == pytest.approx(1.0, rel=0.005)
    assert geometry.length_m(lot) == pytest.approx(400, rel=0.005)


def test_a_line_measures_its_length_and_a_point_nothing():
    pipe = geometry.validate({"type": "LineString", "coordinates": [at(0, 0), at(30, 40)]})
    assert geometry.length_m(pipe) == pytest.approx(50, rel=0.005)
    assert geometry.length_m(geometry.validate(point(5, 5))) == 0.0


def test_one_degree_of_latitude_is_about_111_km():
    assert geometry.distance_m((LON, 0.0), (LON, 1.0)) == pytest.approx(111_195, rel=0.001)


def test_validate_keeps_only_type_and_coordinates_as_floats():
    clean = geometry.validate({"type": "Point", "coordinates": [-73, 7, 900], "id": "x"})
    assert clean == {"type": "Point", "coordinates": [-73.0, 7.0]}


@pytest.mark.parametrize(
    ("shape", "reason"),
    [
        ({"type": "MultiPolygon", "coordinates": []}, "tipo"),
        ({"type": "Point", "coordinates": [-73]}, "longitud, latitud"),
        ({"type": "Point", "coordinates": [True, 7]}, "números"),
        ({"type": "Point", "coordinates": [float("nan"), 7]}, "finito"),
        ({"type": "Point", "coordinates": [-73, 95]}, "rango"),
        ({"type": "LineString", "coordinates": [at(0, 0), at(0, 0)]}, "dos puntos distintos"),
        ({"type": "Polygon", "coordinates": []}, "contorno"),
        (
            {"type": "Polygon", "coordinates": [square(100)["coordinates"][0]] * 2},
            "huecos",
        ),
        (
            {"type": "Polygon", "coordinates": [[at(0, 0), at(100, 0), at(100, 100)]]},
            "mismo punto",
        ),
        (
            {"type": "Polygon", "coordinates": [[at(0, 0), at(100, 0), at(0, 0)]]},
            "tres puntos",
        ),
        (
            # Un moño: las aristas 1 y 3 se cruzan en el centro.
            {
                "type": "Polygon",
                "coordinates": [[at(0, 0), at(100, 100), at(100, 0), at(0, 100), at(0, 0)]],
            },
            "se cruza",
        ),
        (
            {
                "type": "Polygon",
                "coordinates": [[at(0, 0), at(50, 0), at(100, 0.001), at(0, 0)]],
            },
            "no tiene área",
        ),
    ],
)
def test_figures_that_make_no_sense_are_refused_with_the_reason(shape, reason):
    with pytest.raises(InvalidGeometryError, match=reason):
        geometry.validate(shape)


def test_a_figure_with_too_many_points_is_refused():
    line = {"type": "LineString", "coordinates": [at(i, 0) for i in range(2001)]}
    with pytest.raises(InvalidGeometryError, match="2000"):
        geometry.validate(line)


def test_outside_forgives_the_gps_margin_near_the_border():
    farm = geometry.validate(square(100))
    assert not geometry.outside(point(50, 50), farm)
    # A 3 m del lindero, por fuera: es el error del GPS.
    assert not geometry.outside(point(50, -3), farm)
    assert geometry.outside(point(50, -20), farm)
    assert geometry.outside(square(20, 90, 40), farm)
    assert not geometry.outside(square(20, 40, 40), farm)


def test_neighbor_lots_that_share_a_border_do_not_overlap():
    west = geometry.validate(square(50))
    assert not geometry.overlaps(west, geometry.validate(square(50, east_m=50)))
    # Dos metros encima del vecino: también es el GPS.
    assert not geometry.overlaps(west, geometry.validate(square(50, east_m=48)))
    assert geometry.overlaps(west, geometry.validate(square(50, east_m=25)))
    # Uno dentro del otro también se pisa.
    assert geometry.overlaps(geometry.validate(square(100)), geometry.validate(square(20, 40, 40)))


def test_a_pipe_that_cuts_across_the_notch_of_an_l_shaped_farm_is_outside():
    # Los dos extremos de la tubería están dentro del lindero, pero el tramo cruza el hueco de
    # la L: por eso el borde se recorre y no basta con mirar los vértices.
    corners = [(0, 0), (100, 0), (100, 30), (30, 30), (30, 100), (0, 100), (0, 0)]
    farm = geometry.validate({"type": "Polygon", "coordinates": [[at(x, y) for x, y in corners]]})
    pipe = {"type": "LineString", "coordinates": [at(90, 15), at(15, 90)]}
    assert all(geometry.outside(point(x, y), farm) is False for x, y in ((90, 15), (15, 90)))
    assert geometry.outside(geometry.validate(pipe), farm)
