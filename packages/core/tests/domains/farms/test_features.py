import uuid

import pytest

from avonitor_core.domains.farms import features
from avonitor_core.domains.farms.features import InvalidFeatureError, Placed


def test_each_kind_takes_only_its_shape(square, line, point):
    features.validate_feature("valve", point(1, 1), {})
    features.validate_feature("landmark", square(10), {})
    with pytest.raises(InvalidFeatureError, match="LineString, no como Point"):
        features.validate_feature("main_line", point(1, 1), {})
    with pytest.raises(InvalidFeatureError, match="tipo 'pozo'"):
        features.validate_feature("pozo", point(1, 1), {})
    # El motivo de la geometría llega tal cual.
    with pytest.raises(InvalidFeatureError, match="dos puntos distintos"):
        features.validate_feature("tree_row", line((0, 0), (0, 0)), {})


def test_properties_are_short_notes_and_known_numbers_have_a_range(point):
    shape, props = features.validate_feature(
        "valve", point(1, 1), {"diameter_mm": 32, "marca": "Azud", "abierta": True}
    )
    assert props == {"diameter_mm": 32.0, "marca": "Azud", "abierta": True}
    assert shape["type"] == "Point"
    for bad, reason in (
        ({"diameter_mm": 2}, "va de 4 a 500"),
        ({"spacing_m": "7"}, "es un número"),
        ({"nota": "x" * 201}, "200 letras"),
        ({"nota": {"a": 1}}, "200 letras"),
        ({"nota": float("inf")}, "200 letras"),
        ({f"p{i}": i for i in range(21)}, "hasta 20"),
    ):
        with pytest.raises(InvalidFeatureError, match=reason):
            features.validate_feature("valve", point(1, 1), bad)


def test_a_row_of_70_m_every_7_m_holds_11_trees(line, square):
    row = features.measures("tree_row", line((0, 0), (70, 0)), {"spacing_m": 7.0})
    assert row.length_m == pytest.approx(70, rel=0.005)
    assert row.tree_count == 11
    assert features.measures("tree_row", line((0, 0), (70, 0)), {}).tree_count is None
    lot = features.measures("plot", square(100), {})
    assert lot.area_ha == pytest.approx(1.0, rel=0.005) and lot.tree_count is None


def test_the_stored_area_has_two_decimals_and_is_never_zero(square):
    assert features.stored_area_ha(square(100)) == 1.0
    assert features.stored_area_ha(square(5)) == 0.01


def test_warnings_name_what_looks_like_a_capture_error(square, point):
    north, south = uuid.uuid4(), uuid.uuid4()
    names = {north: "Lote norte", south: "Lote sur"}
    boundary = Placed(uuid.uuid4(), "boundary", None, square(100))
    lot = Placed(uuid.uuid4(), "plot", south, square(50))
    placed = [boundary, lot]

    valve = Placed(uuid.uuid4(), "valve", south, point(80, 80))
    assert features.warnings_for(valve, placed, names) == ["Se sale del lote Lote sur"]
    far = Placed(uuid.uuid4(), "node_site", None, point(150, 50))
    assert features.warnings_for(far, placed, names) == ["Se sale del lindero de la finca"]
    inside = Placed(uuid.uuid4(), "valve", south, point(10, 10))
    assert features.warnings_for(inside, placed, names) == []

    overlapping = Placed(uuid.uuid4(), "plot", north, square(50, 25, 0))
    assert features.warnings_for(overlapping, placed, names) == ["Pisa el lote Lote sur"]
    small = Placed(boundary.id, "boundary", None, square(40))
    assert features.warnings_for(small, placed, names) == ["El lote Lote sur se sale del lindero"]
