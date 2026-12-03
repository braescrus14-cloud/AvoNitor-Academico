import logging

import pytest
from pydantic import ValidationError

from avonitor_api.config import MIN_SECRET_KEY_LENGTH, PLACEHOLDER_SECRET_KEYS, ApiSettings

REAL_KEY = "clave-de-prueba-" + "x" * 32


def build(**values: str) -> ApiSettings:
    """Crea los ajustes sin leer el .env del equipo, para que la prueba no dependa de él."""
    return ApiSettings(_env_file=None, **values)


@pytest.mark.parametrize("key", ["", "cambia-esto", "clave-falsa-solo-para-desarrollo", "corta"])
def test_outside_development_rejects_missing_example_or_short_key(key: str):
    with pytest.raises(ValidationError, match="API_SECRET_KEY"):
        build(api_env="production", api_secret_key=key)


def test_outside_development_accepts_real_key():
    assert build(api_env="production", api_secret_key=REAL_KEY).api_secret_key == REAL_KEY


def test_development_starts_without_key():
    assert build(api_env="development", api_secret_key="").api_env == "development"


def test_environment_name_is_not_case_sensitive():
    assert build(api_env=" Development ", api_secret_key="").api_secret_key == ""


def test_without_api_env_assumes_production_and_requires_key(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("API_ENV", raising=False)
    with pytest.raises(ValidationError, match="API_SECRET_KEY"):
        ApiSettings(_env_file=None, api_secret_key="")


@pytest.mark.parametrize("minutes", ["0", "1441"])
def test_token_cannot_last_more_than_a_day_or_nothing(minutes: str):
    with pytest.raises(ValidationError, match="api_token_ttl_min"):
        build(api_env="development", api_token_ttl_min=minutes)


def test_development_without_key_signs_with_a_random_one():
    first, second = build(api_env="development"), build(api_env="development")
    assert len(first.signing_key) >= MIN_SECRET_KEY_LENGTH
    assert first.signing_key == first.signing_key != second.signing_key


def test_real_key_is_the_signing_key():
    assert build(api_env="production", api_secret_key=REAL_KEY).signing_key == REAL_KEY


@pytest.mark.parametrize("key", [*sorted(PLACEHOLDER_SECRET_KEYS), "corta"])
def test_development_never_signs_with_an_example_or_short_key(
    key: str, caplog: pytest.LogCaptureFixture
):
    with caplog.at_level(logging.WARNING, logger="avonitor_api.config"):
        signing_key = build(api_env="development", api_secret_key=key).signing_key
    assert signing_key != key and len(signing_key) >= MIN_SECRET_KEY_LENGTH
    assert "no sirven entre réplicas" in caplog.text


def test_development_with_real_key_signs_with_it():
    assert build(api_env="development", api_secret_key=REAL_KEY).signing_key == REAL_KEY
