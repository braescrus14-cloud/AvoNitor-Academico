import json
from contextlib import nullcontext

import pytest

from avonitor_core.domains.irrigation import cli
from avonitor_core.domains.irrigation.service import IrrigationService

# Recorte del `metadata.json` de `ml/models/irrigation/irrigation-0.2.0/`.
METADATA = {
    "model_version": "irrigation-0.2.0",
    "candidate": "gradient_boosting/temporal",
    "trained_at": "2026-11-19T02:49:06+00:00",
    "commit": "0efacaa",
    "features": ["soil_moisture_pct", "irrigation_hours_24h", "hours_since_irrigation"],
    "threshold": 0.21,
    "params": {"learning_rate": 0.05},
    "test_metrics": {"recall": 0.7453, "confusion_matrix": {"true_positive": 1762}},
}


@pytest.fixture
def metadata(tmp_path, monkeypatch, session):
    monkeypatch.setattr(cli, "SessionLocal", lambda: nullcontext(session))
    path = tmp_path / "metadata.json"
    path.write_text(json.dumps(METADATA), encoding="utf-8")
    return path


def test_registers_and_activates_the_exported_model(session, metadata, capsys):
    assert cli.main([str(metadata)]) == 0
    model = IrrigationService(session).active_model()
    assert (model.version, model.algorithm, model.threshold) == (
        "irrigation-0.2.0",
        "gradient_boosting/temporal",
        0.21,
    )
    assert model.features == METADATA["features"]
    assert model.metrics == METADATA["test_metrics"]
    assert "vigente (3 features)" in capsys.readouterr().out


def test_can_register_without_activating(session, metadata):
    assert cli.main([str(metadata), "--no-activate"]) == 0
    assert IrrigationService(session).active_model() is None


def test_the_same_version_twice_fails(metadata, capsys):
    assert cli.main([str(metadata)]) == 0
    assert cli.main([str(metadata)]) == 1
    assert "ya está registrado" in capsys.readouterr().err


@pytest.mark.parametrize(
    "content", ["{no es json", json.dumps({**METADATA, "threshold": 2})], ids=["json", "umbral"]
)
def test_an_invalid_metadata_file_fails_with_a_message(metadata, capsys, content):
    metadata.write_text(content, encoding="utf-8")
    assert cli.main([str(metadata)]) == 1
    assert str(metadata) in capsys.readouterr().err
