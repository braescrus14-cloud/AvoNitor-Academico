from avonitor_ml.common.paths import CONFIGS_DIR


def test_irrigation_config_exists():
    assert (CONFIGS_DIR / "irrigation.yaml").is_file()
