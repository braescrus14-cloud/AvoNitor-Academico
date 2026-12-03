import uuid
from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from avonitor_core.domains.devices.models import Node
from avonitor_core.domains.farms.features import InvalidFeatureError
from avonitor_core.domains.farms.schemas import (
    CropCreate,
    FarmCreate,
    FarmUpdate,
    FeatureCreate,
    FeatureUpdate,
    PlotCreate,
    PlotUpdate,
)
from avonitor_core.domains.farms.service import (
    DuplicateFarmError,
    FarmNotFoundError,
    FarmService,
)

FARM = FarmCreate(
    mqtt_farm_id="finca-uts",
    name="Finca UTS",
    municipality="Bucaramanga, Santander",
    latitude=Decimal("7.119349"),
    longitude=Decimal("-73.122741"),
)


def test_create_and_get_farm_by_public_id(session):
    service = FarmService(session)
    created = service.create_farm(FARM)
    assert service.get_farm("finca-uts") == created
    assert [f.mqtt_farm_id for f in service.list_farms()] == ["finca-uts"]


def test_public_id_is_unique(session):
    service = FarmService(session)
    service.create_farm(FARM)
    with pytest.raises(DuplicateFarmError, match="finca-uts"):
        service.create_farm(FARM)


def test_unknown_farm_is_reported(session):
    with pytest.raises(FarmNotFoundError, match="finca-x"):
        FarmService(session).get_farm("finca-x")


@pytest.mark.parametrize("public_id", ["Finca-UTS", "finca uts", "finca_uts", "-finca", ""])
def test_public_id_follows_the_topic_format(public_id):
    with pytest.raises(ValidationError):
        FarmCreate.model_validate({**FARM.model_dump(), "mqtt_farm_id": public_id})


@pytest.mark.parametrize(("field", "value"), [("latitude", 90.1), ("longitude", -180.1)])
def test_coordinates_out_of_range_are_rejected(field, value):
    with pytest.raises(ValidationError):
        FarmCreate.model_validate({**FARM.model_dump(), field: value})


def test_plot_names_are_unique_within_a_farm(session):
    service = FarmService(session)
    service.create_farm(FARM)
    service.add_plot("finca-uts", PlotCreate(name="Lote 1", area_ha=Decimal("1.5")))
    with pytest.raises(DuplicateFarmError, match="Lote 1"):
        service.add_plot("finca-uts", PlotCreate(name="Lote 1"))


def test_plot_area_must_be_positive():
    with pytest.raises(ValidationError):
        PlotCreate(name="Lote 1", area_ha=Decimal("0"))


def test_crops_belong_to_an_existing_plot(session):
    service = FarmService(session)
    service.create_farm(FARM)
    plot = service.add_plot("finca-uts", PlotCreate(name="Lote 1"))
    crop = service.add_crop(plot.id, CropCreate(variety="Hass"))
    assert service.list_crops(plot.id) == [crop]
    with pytest.raises(FarmNotFoundError):
        service.add_crop(uuid.UUID(int=0), CropCreate(variety="Hass"))


def test_the_variety_of_a_plot_is_its_latest_crop(session):
    service = FarmService(session)
    service.create_farm(FARM)
    plot = service.add_plot("finca-uts", PlotCreate(name="Lote 1"))
    assert service.plot_variety(plot.id) is None
    service.add_crop(plot.id, CropCreate(variety="Hass", planted_at=date(2025, 3, 1)))
    service.add_crop(plot.id, CropCreate(variety="Lorena", planted_at=date(2020, 5, 1)))
    assert service.plot_variety(plot.id) == "Hass"


def test_plot_belongs_to_farm_detects_other_farms(session):
    service = FarmService(session)
    uts = service.create_farm(FARM)
    other = service.create_farm(FARM.model_copy(update={"mqtt_farm_id": "finca-dos"}))
    plot = service.add_plot("finca-uts", PlotCreate(name="Lote 1"))
    assert service.plot_belongs_to_farm(plot.id, uts.id)
    assert not service.plot_belongs_to_farm(plot.id, other.id)


def test_update_farm_changes_only_what_comes(session):
    service = FarmService(session)
    service.create_farm(FARM)
    updated = service.update_farm(
        "finca-uts", FarmUpdate(name="Finca editada", latitude=Decimal("7.2"))
    )
    assert (updated.name, updated.latitude) == ("Finca editada", Decimal("7.2"))
    assert (updated.municipality, updated.mqtt_farm_id) == (FARM.municipality, "finca-uts")
    assert service.get_farm("finca-uts").name == "Finca editada"


def test_update_farm_rejects_unknown_farms_and_out_of_range_coordinates(session):
    with pytest.raises(FarmNotFoundError):
        FarmService(session).update_farm("finca-x", FarmUpdate(name="X"))
    with pytest.raises(ValidationError):
        FarmUpdate(latitude=Decimal("91"))
    with pytest.raises(ValidationError):
        FarmUpdate(mqtt_farm_id="otra")


def test_update_plot_renames_and_changes_area_only_with_what_comes(session):
    service = FarmService(session)
    service.create_farm(FARM)
    service.add_plot("finca-uts", PlotCreate(name="Lote 1", area_ha=Decimal("1.5")))
    renamed = service.update_plot("finca-uts", "Lote 1", PlotUpdate(name="Lote norte"))
    assert (renamed.name, renamed.area_ha) == ("Lote norte", Decimal("1.5"))
    resized = service.update_plot(
        "finca-uts", "Lote norte", PlotUpdate(area_ha=Decimal("2.25"), name=None)
    )
    assert (resized.name, resized.area_ha) == ("Lote norte", Decimal("2.25"))
    with pytest.raises(FarmNotFoundError):
        service.get_plot("finca-uts", "Lote 1")


def test_update_plot_refuses_a_taken_name_and_unknown_plots(session):
    service = FarmService(session)
    service.create_farm(FARM)
    service.add_plot("finca-uts", PlotCreate(name="Lote 1"))
    service.add_plot("finca-uts", PlotCreate(name="Lote 2"))
    with pytest.raises(DuplicateFarmError, match="Lote 2"):
        service.update_plot("finca-uts", "Lote 1", PlotUpdate(name="Lote 2"))
    with pytest.raises(FarmNotFoundError):
        service.update_plot("finca-uts", "Lote 9", PlotUpdate(name="Lote 3"))
    # El mismo nombre no choca consigo mismo.
    assert service.update_plot("finca-uts", "Lote 1", PlotUpdate(name="Lote 1")).name == "Lote 1"


def test_delete_plot_takes_its_crops_with_it(session):
    service = FarmService(session)
    service.create_farm(FARM)
    plot = service.add_plot("finca-uts", PlotCreate(name="Lote 1"))
    service.add_crop(plot.id, CropCreate(variety="Hass"))
    service.delete_plot("finca-uts", "Lote 1")
    assert service.list_plots("finca-uts") == []
    assert service.list_crops(plot.id) == []
    with pytest.raises(FarmNotFoundError):
        service.delete_plot("finca-uts", "Lote 1")


@pytest.fixture
def surveyed(session):
    """Una finca con dos lotes, sin nada levantado."""
    service = FarmService(session)
    service.create_farm(FARM)
    south = service.add_plot("finca-uts", PlotCreate(name="Lote sur"))
    north = service.add_plot("finca-uts", PlotCreate(name="Lote norte", area_ha=Decimal("3")))
    other = service.create_farm(FARM.model_copy(update={"mqtt_farm_id": "finca-dos"}))
    return service, south, north, other


def test_the_outline_of_a_plot_sets_its_area(surveyed, square):
    service, south, _, _ = surveyed
    saved = service.add_feature(
        "finca-uts", FeatureCreate(kind="plot", plot_id=south.id, geometry=square(100))
    )
    assert saved.area_ha == pytest.approx(1.0, rel=0.005)
    assert saved.warnings == []
    assert service.get_plot("finca-uts", "Lote sur").area_ha == Decimal("1.00")
    service.update_feature("finca-uts", saved.id, FeatureUpdate(geometry=square(50)))
    assert service.get_plot("finca-uts", "Lote sur").area_ha == Decimal("0.25")
    service.delete_feature("finca-uts", saved.id)
    assert service.list_features("finca-uts") == []
    # El área queda la última medida: sigue siendo la mejor que hay.
    assert service.get_plot("finca-uts", "Lote sur").area_ha == Decimal("0.25")


def test_one_boundary_per_farm_and_one_outline_per_plot(surveyed, square):
    service, south, _, _ = surveyed
    boundary = FeatureCreate(kind="boundary", geometry=square(200))
    service.add_feature("finca-uts", boundary)
    with pytest.raises(DuplicateFarmError, match="ya tiene lindero"):
        service.add_feature("finca-uts", boundary)
    outline = FeatureCreate(kind="plot", plot_id=south.id, geometry=square(50))
    service.add_feature("finca-uts", outline)
    with pytest.raises(DuplicateFarmError, match="Lote sur"):
        service.add_feature("finca-uts", outline)


def test_a_feature_cannot_point_at_the_plot_of_another_farm(surveyed, point, square):
    service, south, _, other = surveyed
    foreign = service.add_plot("finca-dos", PlotCreate(name="Lote sur"))
    with pytest.raises(FarmNotFoundError, match="no tiene ese lote"):
        service.add_feature(
            "finca-uts", FeatureCreate(kind="valve", plot_id=foreign.id, geometry=point(1, 1))
        )
    with pytest.raises(InvalidFeatureError, match="plot_id"):
        service.add_feature("finca-uts", FeatureCreate(kind="plot", geometry=square(10)))
    with pytest.raises(InvalidFeatureError, match="lindero es de la finca"):
        service.add_feature(
            "finca-uts", FeatureCreate(kind="boundary", plot_id=south.id, geometry=square(10))
        )
    saved = service.add_feature("finca-uts", FeatureCreate(kind="tree", geometry=point(1, 1)))
    with pytest.raises(FarmNotFoundError, match="no tiene el elemento"):
        service.delete_feature(other.mqtt_farm_id, saved.id)


def test_features_come_with_their_measures_and_warnings(surveyed, square, line, point):
    service, south, north, _ = surveyed
    service.add_feature("finca-uts", FeatureCreate(kind="boundary", geometry=square(100)))
    service.add_feature(
        "finca-uts", FeatureCreate(kind="plot", plot_id=south.id, geometry=square(50))
    )
    row = FeatureCreate(
        kind="tree_row",
        plot_id=south.id,
        name="Hilera 1",
        geometry=line((5, 5), (5, 40)),
        properties={"spacing_m": 7},
        accuracy_m=Decimal("3.5"),
    )
    saved = service.add_feature("finca-uts", row)
    assert (saved.tree_count, saved.warnings) == (6, [])
    overlapping = FeatureCreate(kind="plot", plot_id=north.id, geometry=square(50, 25, 0))
    assert service.add_feature("finca-uts", overlapping).warnings == ["Pisa el lote Lote sur"]
    stray = service.add_feature("finca-uts", FeatureCreate(kind="valve", geometry=point(150, 5)))
    assert stray.warnings == ["Se sale del lindero de la finca"]
    kinds = [feature.kind for feature in service.list_features("finca-uts")]
    assert sorted(kinds) == ["boundary", "plot", "plot", "tree_row", "valve"]


def test_an_update_keeps_what_does_not_come_and_checks_the_kind(surveyed, line, point):
    service, _, _, _ = surveyed
    saved = service.add_feature(
        "finca-uts",
        FeatureCreate(kind="main_line", name="Principal", geometry=line((0, 0), (30, 40))),
    )
    renamed = service.update_feature(
        "finca-uts", saved.id, FeatureUpdate(properties={"diameter_mm": 50})
    )
    assert renamed.name == "Principal"
    assert renamed.length_m == pytest.approx(50, rel=0.005)
    assert renamed.properties == {"diameter_mm": 50.0}
    with pytest.raises(InvalidFeatureError, match="LineString"):
        service.update_feature("finca-uts", saved.id, FeatureUpdate(geometry=point(1, 1)))


def test_the_site_of_a_node_goes_in_the_plot_of_the_node(session, surveyed, square, point):
    service, south, north, other = surveyed
    farm = service.get_farm("finca-uts")
    node = Node(farm_id=farm.id, plot_id=south.id, mqtt_node_id="nodo-01", name="Nodo 01")
    spare = Node(farm_id=farm.id, plot_id=north.id, mqtt_node_id="nodo-02", name="Nodo 02")
    foreign = Node(
        farm_id=other.id,
        plot_id=service.add_plot("finca-dos", PlotCreate(name="Lote")).id,
        mqtt_node_id="nodo-01",
        name="Ajeno",
    )
    session.add_all([node, spare, foreign])
    session.commit()
    service.add_feature(
        "finca-uts", FeatureCreate(kind="plot", plot_id=south.id, geometry=square(50))
    )

    site = service.add_feature(
        "finca-uts", FeatureCreate(kind="node_site", node_id=node.id, geometry=point(10, 10))
    )
    assert (site.node_id, site.plot_id, site.warnings) == (node.id, south.id, [])
    with pytest.raises(DuplicateFarmError, match="ya tiene su sitio"):
        service.add_feature(
            "finca-uts", FeatureCreate(kind="node_site", node_id=node.id, geometry=point(1, 1))
        )
    # Fuera del contorno del lote del nodo: se guarda, con la advertencia.
    moved = service.update_feature("finca-uts", site.id, FeatureUpdate(geometry=point(80, 10)))
    assert moved.warnings == ["Se sale del lote Lote sur"]
    # Otro nodo en el mismo sitio: el sitio pasa al lote de ese nodo.
    swapped = service.update_feature("finca-uts", site.id, FeatureUpdate(node_id=spare.id))
    assert (swapped.node_id, swapped.plot_id) == (spare.id, north.id)

    with pytest.raises(FarmNotFoundError, match="no tiene ese nodo"):
        service.add_feature(
            "finca-uts", FeatureCreate(kind="node_site", node_id=foreign.id, geometry=point(1, 1))
        )
    with pytest.raises(InvalidFeatureError, match="Solo el sitio de un nodo"):
        service.add_feature(
            "finca-uts", FeatureCreate(kind="valve", node_id=node.id, geometry=point(1, 1))
        )
    with pytest.raises(InvalidFeatureError, match="está en otro lote"):
        service.add_feature(
            "finca-uts",
            FeatureCreate(
                kind="node_site", node_id=node.id, plot_id=north.id, geometry=point(1, 1)
            ),
        )
