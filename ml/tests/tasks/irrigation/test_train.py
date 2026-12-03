import json

from avonitor_ml.tasks.irrigation import train
from avonitor_ml.tasks.irrigation.hourly_features import feature_config
from avonitor_ml.tasks.irrigation.models import add_context_columns, feature_columns
from avonitor_ml.tasks.irrigation.report import write_report


def test_context_set_adds_the_declared_soil_texture(dataset, configs):
    _, irrigation = configs
    frame = add_context_columns(dataset, irrigation)
    columns = feature_columns("context", irrigation)
    assert columns[-5:] == [f"soil_{name}" for name in irrigation["training"]["soil_textures"]]
    assert (frame[columns[-5:]].sum(axis=1) == 1).all()


def test_test_sites_never_appear_in_training(dataset):
    train_index, test_index = train.split_sites(dataset, 0.2, seed=0)
    train_sites = set(dataset.iloc[train_index]["site_id"])
    test_sites = set(dataset.iloc[test_index]["site_id"])
    assert test_sites and not train_sites & test_sites


def test_training_compares_models_exports_and_reports(dataset, configs, tmp_path):
    _, irrigation = configs
    run = train.run_training(add_context_columns(dataset, irrigation), irrigation, seed=0)
    assert set(run["results"]) == {
        f"{model}/{feature_set}"
        for model in irrigation["training"]["candidates"]
        for feature_set in irrigation["training"]["feature_sets"]
    }
    chosen = train.choose_model(run["results"], ["base", "temporal"])
    assert run["results"][chosen]["feature_set"] in {"base", "temporal"}

    run["slices"], run["importance"] = {}, {"soil_moisture_pct": 0.1}
    version_dir = train.export_model(chosen, run["results"][chosen], irrigation, {}, tmp_path)
    metadata = json.loads((version_dir / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["features"] == run["results"][chosen]["features"]
    assert metadata["feature_config"] == feature_config(irrigation)
    assert 0 < metadata["threshold"] < 1
    assert (version_dir / "model.joblib").exists()

    summary = {"rows": len(dataset), "sites": 10, "positive_share": 0.3}
    report_dir = write_report(run, chosen, irrigation, summary, tmp_path / "reports")
    assert "Árbol de Decisión frente a Random Forest" in (report_dir / "report.md").read_text(
        encoding="utf-8"
    )
