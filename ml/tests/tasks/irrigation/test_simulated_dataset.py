from avonitor_ml.tasks.irrigation.labeling import TARGET
from avonitor_ml.tasks.irrigation.simulated_dataset import build_dataset, summarize


def test_dataset_has_features_label_baselines_and_review_columns(dataset, configs, dataset_rows):
    _, irrigation = configs
    for column in [*irrigation["features"], *irrigation["temporal_features"], TARGET,
                   "rule_v1", "firmware_v15", "site_id", "soil_texture", "enso_phase"]:  # fmt: skip
        assert column in dataset.columns
    assert set(dataset[TARGET]) <= {0, 1}
    assert len(dataset) == dataset_rows


def test_same_seed_gives_the_same_dataset(dataset, configs, dataset_rows):
    simulation, irrigation = configs
    again, _ = build_dataset(simulation, irrigation, seed=5, rows=dataset_rows, sites=10)
    assert again.equals(dataset)


def test_summary_reports_balance_and_baselines(dataset, configs):
    summary = summarize(dataset, configs[0], seed=5)
    assert 0 < summary["positive_share"] < 1
    assert set(summary["baseline_accuracy"]) == {"rule_v1", "firmware_v15"}
