import pytest

from avonitor_ml.common.config import load_task_config
from avonitor_ml.tasks.irrigation.labeling import LabelingThresholds
from avonitor_ml.tasks.irrigation.varieties import cold_block_c, races_of, variety_traits

CONFIG = load_task_config("irrigation")


def test_known_varieties_keep_their_own_cold_threshold():
    assert cold_block_c("Hass", CONFIG) == 2.0
    assert cold_block_c("lorena", CONFIG) == 4.0


def test_hybrids_take_the_threshold_of_the_most_sensitive_race():
    assert races_of("Choquette", CONFIG)["antillana"] == pytest.approx(0.5)
    assert cold_block_c("choquette", CONFIG) == 4.0


def test_an_unknown_variety_is_treated_as_the_most_cold_sensitive():
    assert races_of("Fuerte de don José", CONFIG) == {
        "antillana": 1.0,
        "guatemalteca": 0.0,
        "mexicana": 0.0,
    }
    assert cold_block_c("Fuerte de don José", CONFIG) == 4.0


def test_traits_are_features_not_names():
    traits = variety_traits(["hass", "booth-8", "otra"], CONFIG)
    assert list(traits.columns) == [
        "race_antillana_share",
        "race_guatemalteca_share",
        "race_mexicana_share",
        "variety_cold_block_c",
    ]
    assert traits.iloc[:, :3].sum(axis=1).tolist() == pytest.approx([1.0, 1.0, 1.0])


def test_every_catalog_variety_works_with_the_v1_rule():
    for name in CONFIG["varieties"]:
        LabelingThresholds.from_config(CONFIG, name, "dht22")
