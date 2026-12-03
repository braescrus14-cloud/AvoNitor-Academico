import json

import pytest
from sklearn.dummy import DummyClassifier

from avonitor_ml.tasks.irrigation import train
from avonitor_ml.tasks.irrigation.complete_metadata import complete_metadata
from avonitor_ml.tasks.irrigation.hourly_features import feature_config


@pytest.fixture
def exported_without_block(configs, tmp_path):
    """Un modelo exportado como `irrigation-0.2.0`: sin `feature_config` en `metadata.json`."""
    _, irrigation = configs
    columns = [*irrigation["features"], *irrigation["temporal_features"]]
    result = {"_model": DummyClassifier(), "features": columns, "threshold": 0.3, "params": {},
              "cv_metrics": {}, "test_metrics": {}}  # fmt: skip
    version_dir = train.export_model("dummy/temporal", result, irrigation, {}, tmp_path)
    path = version_dir / "metadata.json"
    metadata = json.loads(path.read_text(encoding="utf-8"))
    assert metadata.pop("feature_config") == feature_config(irrigation)
    path.write_text(json.dumps(metadata), encoding="utf-8")
    return version_dir


def read(version_dir):
    return json.loads((version_dir / "metadata.json").read_text(encoding="utf-8"))


def test_adds_the_block_once_and_keeps_the_rest(exported_without_block, configs):
    _, irrigation = configs
    before = read(exported_without_block)
    assert complete_metadata(exported_without_block, irrigation) is True
    after = read(exported_without_block)
    assert after.pop("feature_config") == feature_config(irrigation)
    assert after == before
    assert complete_metadata(exported_without_block, irrigation) is False


def test_refuses_a_config_whose_features_changed(exported_without_block, configs):
    _, irrigation = configs
    changed = {**irrigation, "temporal_features": irrigation["temporal_features"][:-1]}
    with pytest.raises(ValueError, match="cambió"):
        complete_metadata(exported_without_block, changed)


def test_never_replaces_an_existing_block(exported_without_block, configs):
    _, irrigation = configs
    complete_metadata(exported_without_block, irrigation)
    other = {**irrigation, "varieties": {**irrigation["varieties"], "nueva": {"antillana": 1.0}}}
    with pytest.raises(ValueError, match="distinto"):
        complete_metadata(exported_without_block, other)
