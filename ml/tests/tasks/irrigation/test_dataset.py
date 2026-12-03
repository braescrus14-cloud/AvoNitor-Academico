import json

import pandas as pd
import pytest

from avonitor_ml.common.config import load_task_config
from avonitor_ml.tasks.irrigation.dataset import build, class_balance
from avonitor_ml.tasks.irrigation.labeling import RULE_COLUMN, TARGET, LabelRule
from avonitor_ml.tasks.irrigation.synthetic import VARIETY_COLUMN, generate_dataset

CONFIG = load_task_config("irrigation")
ROWS = 5000
SEED = 7


@pytest.fixture(scope="module")
def dataset() -> pd.DataFrame:
    return generate_dataset(ROWS, "dht22", CONFIG, SEED)


def test_columns_are_the_model_features_plus_label_and_review_columns(dataset):
    assert list(dataset.columns) == [*CONFIG["features"], TARGET, RULE_COLUMN, VARIETY_COLUMN]


def test_one_dataset_mixes_the_three_varieties(dataset):
    shares = dataset[VARIETY_COLUMN].value_counts(normalize=True)
    assert set(shares.index) == set(CONFIG["synthetic"]["variety_weights"])
    assert shares.between(0.3, 0.37).all()


def test_cold_block_uses_the_most_conservative_guard_for_every_variety(dataset):
    # La guarda de Lorena y Criollo (4,0 + 0,5 °C) se aplica también a Hass. La etiqueta sale
    # del estado real, así que el borde se mira lejos del ruido del DHT22.
    cold_hass = dataset[(dataset[VARIETY_COLUMN] == "hass") & (dataset["air_temperature_c"] < 3.0)]
    assert not cold_hass.empty
    assert (cold_hass[TARGET] == 0).all()


def test_same_seed_gives_same_dataset():
    first = generate_dataset(500, "dht22", CONFIG, SEED)
    second = generate_dataset(500, "dht22", CONFIG, SEED)
    pd.testing.assert_frame_equal(first, second)


def test_classes_stay_within_the_configured_balance(dataset):
    low, high = CONFIG["synthetic"]["balance_range"]
    assert low <= dataset[TARGET].mean() <= high


def test_every_rule_appears_so_the_model_sees_all_edges(dataset):
    assert set(dataset[RULE_COLUMN]) == {rule.value for rule in LabelRule}


def test_readings_stay_within_contract_ranges(dataset):
    assert dataset["soil_moisture_pct"].between(0, 100).all()
    assert dataset["air_humidity_pct"].between(0, 100).all()
    assert dataset["precipitation_probability_pct"].between(0, 100).all()
    assert (dataset["precipitation_mm"] >= 0).all()
    assert set(dataset["light_detected"]) <= {0, 1}


def test_only_rule_r6_recommends_irrigation(dataset):
    recommended = dataset[dataset[TARGET] == 1]
    assert (recommended[RULE_COLUMN] == LabelRule.SOIL_DEPLETED.value).all()


def test_class_balance_flags_an_unbalanced_dataset():
    frame = pd.DataFrame({TARGET: [1, 0, 0, 0, 0], RULE_COLUMN: ["R6", "R5", "R5", "R1", "R3"]})
    summary = class_balance(frame, (0.35, 0.65))
    assert summary["positive_share"] == 0.2
    assert summary["is_balanced"] is False
    assert summary["rule_counts"]["R5"] == 2


def test_build_writes_csv_and_summary(tmp_path):
    summary = build("dht22", 1000, SEED, tmp_path)
    saved = json.loads((tmp_path / "synthetic-v1.json").read_text(encoding="utf-8"))
    assert saved == summary
    assert sum(saved["variety_counts"].values()) == 1000
    assert len(pd.read_csv(tmp_path / "synthetic-v1.csv")) == 1000
