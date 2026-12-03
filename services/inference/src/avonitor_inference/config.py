"""Configuración del servicio de inferencia: variables de entorno o el `.env` de la raíz."""

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class InferenceSettings(BaseSettings):
    """Variables del servicio (ver `.env.example`)."""

    model_config = SettingsConfigDict(env_file=(".env", "../../.env"), extra="ignore")

    # Carpeta de un modelo exportado por `ml/` (`model.joblib` y `metadata.json`), p. ej.
    # `/models/irrigation/irrigation-0.2.0` en Compose. Sin valor, el servicio arranca sin modelo
    # de riego y `POST /v1/irrigation/predict` responde 503.
    irrigation_model_dir: Path | None = None

    @field_validator("irrigation_model_dir", mode="before")
    @classmethod
    def _empty_means_no_model(cls, value: object) -> object:
        """`IRRIGATION_MODEL_DIR=` vacía es «sin modelo», no la carpeta actual."""
        return None if value == "" else value


settings = InferenceSettings()
