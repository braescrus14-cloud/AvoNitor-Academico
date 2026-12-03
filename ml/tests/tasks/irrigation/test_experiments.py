from avonitor_ml.tasks.irrigation import experiments


def test_experiments_measure_with_farms_kept_apart(dataset, configs, tmp_path):
    _, irrigation = configs
    columns = [*irrigation["features"], *irrigation["temporal_features"]]
    metrics = experiments.cross_validated(dataset, columns, irrigation, seed=0)
    assert 0 <= metrics["f1"] <= 1 and 0 < metrics["threshold"] < 1
    results = {"sensor": {"YL-100": metrics}, "ablation": {"Completo": metrics}}
    folder = experiments.write(results, tmp_path, "v-prueba")
    assert "Sensor de suelo" in (folder / "experiments.md").read_text(encoding="utf-8")
