import pytest

from avonitor_core.domains.devices.kit import InvalidKitError, items_of, plan_kit


def test_plan_numbers_repeated_sensors_and_follows_catalog_order():
    planned = plan_kit([("LDR", 1), ("YL-100", 2)])
    assert [(key, component.model) for key, component in planned] == [
        ("soil_1", "YL-100"),
        ("soil_2", "YL-100"),
        ("light", "LDR"),
    ]


@pytest.mark.parametrize(
    ("items", "message"),
    [([("SHT31", 1)], "no está en el catálogo"), ([("DHT22", 2)], "como mucho 1 DHT22")],
)
def test_plan_rejects_unknown_models_and_too_many_units(items, message):
    with pytest.raises(InvalidKitError, match=message):
        plan_kit(items)


def test_items_count_models_and_keep_unknown_ones_last():
    assert items_of(["LDR", "YL-100", "viejo", "YL-100"]) == [
        ("YL-100", 2),
        ("LDR", 1),
        ("viejo", 1),
    ]
