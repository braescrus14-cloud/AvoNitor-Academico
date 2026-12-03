import json
import logging
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from avonitor_inference.irrigation_model import load_status
from avonitor_inference.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[3]
# El modelo real no está en git (ml/models/README.md): se prueba si está en la máquina.
REAL_MODEL_DIR = Path(
    os.environ.get("IRRIGATION_MODEL_DIR") or REPO_ROOT / "ml/models/irrigation/irrigation-0.2.0"
)


def copy_with_metadata(model_dir: Path, target: Path, **changes) -> Path:
    """Copia el modelo de prueba cambiando (o quitando, con `None`) claves de su metadata."""
    target.mkdir()
    (target / "model.joblib").write_bytes((model_dir / "model.joblib").read_bytes())
    metadata = json.loads((model_dir / "metadata.json").read_text(encoding="utf-8"))
    for key, value in changes.items():
        if value is None:
            metadata.pop(key)
        else:
            metadata[key] = value
    (target / "metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
    return target


def assert_no_model(version_dir: Path, reason: str) -> None:
    status = load_status(version_dir)
    assert status.model is None and reason in status.reason
    client = TestClient(create_app(version_dir))
    assert client.get("/health").json()["irrigation_model"] == "sin modelo"


def test_missing_folder_leaves_the_service_without_model(tmp_path):
    assert_no_model(tmp_path / "no-existe", "No se pudo leer")


def test_metadata_without_feature_config_is_rejected(model_dir, tmp_path):
    target = copy_with_metadata(model_dir, tmp_path / "m", feature_config=None)
    assert_no_model(target, "feature_config")


def test_a_malformed_feature_config_is_rejected(model_dir, tmp_path, feature_config):
    broken = {**feature_config, "unknown_variety": ["antillana"]}
    target = copy_with_metadata(model_dir, tmp_path / "m", feature_config=broken)
    assert_no_model(target, "no sirve")


def test_features_that_this_service_does_not_compute_are_rejected(
    model_dir, tmp_path, feature_names
):
    renamed = [*feature_names[:-1], "variety_name"]
    assert_no_model(copy_with_metadata(model_dir, tmp_path / "m", features=renamed), "variety_name")


def test_features_in_another_order_are_rejected(model_dir, tmp_path, feature_names):
    swapped = [feature_names[1], feature_names[0], *feature_names[2:]]
    assert_no_model(copy_with_metadata(model_dir, tmp_path / "m", features=swapped), "otro orden")


def test_a_corrupt_model_file_is_rejected(model_dir, tmp_path):
    target = copy_with_metadata(model_dir, tmp_path / "m")
    (target / "model.joblib").write_bytes(b"no es un modelo")
    assert_no_model(target, "No se pudo cargar")


def test_warns_when_scikit_learn_differs(model_dir, tmp_path, caplog):
    target = copy_with_metadata(model_dir, tmp_path / "m", scikit_learn="0.0.1")
    with caplog.at_level(logging.WARNING):
        assert load_status(target).model is not None
    assert "scikit-learn 0.0.1" in caplog.text


@pytest.mark.skipif(
    not (REAL_MODEL_DIR / "model.joblib").exists(), reason=f"No hay modelo en {REAL_MODEL_DIR}"
)
def test_real_model_loads_and_predicts(make_payload, caplog):
    with caplog.at_level(logging.WARNING):
        status = load_status(REAL_MODEL_DIR)
    assert status.model is not None, status.reason
    assert "scikit-learn" not in caplog.text  # se sirve con la versión con que se entrenó
    client = TestClient(create_app(REAL_MODEL_DIR))
    assert client.get("/health").json()["irrigation_model"] == status.model.version
    body = client.post("/v1/irrigation/predict", json=make_payload(721)).json()
    assert len(body["features"]) == len(status.model.features) == 38
    assert 0 <= body["probability"] <= 1
