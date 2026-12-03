"""Configuración de la API, leída de variables de entorno o del `.env` de la raíz."""

import logging
import secrets
from datetime import timedelta
from functools import cached_property
from typing import Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEVELOPMENT_ENV = "development"
# Sin API_ENV se asume producción: un servidor al que se le olvide la variable no arranca
# con una clave de ejemplo. En desarrollo, `.env.example` ya trae API_ENV=development.
DEFAULT_ENV = "production"

logger = logging.getLogger(__name__)

# Valores de ejemplo que nunca firman un token: el antiguo valor por defecto y el de
# `.env.example`. Fuera de development la API no arranca con ellos; en development se
# ignoran y se firma con una clave al azar (ver `signing_key`). Ojo: `.env.example` trae
# API_ENV=development, así que un servidor que lo copie tal cual SÍ arranca, solo que sin
# usar la clave conocida.
PLACEHOLDER_SECRET_KEYS = frozenset({"", "cambia-esto", "clave-falsa-solo-para-desarrollo"})

# 32 caracteres es lo mínimo razonable para firmar tokens con HMAC-SHA256;
# `secrets.token_urlsafe(48)` da 64.
MIN_SECRET_KEY_LENGTH = 32

# Duración del token de acceso. El RNF pide 24 h o menos; 8 h cubren una jornada en el campo.
DEFAULT_TOKEN_TTL_MIN = 8 * 60
MAX_TOKEN_TTL_MIN = 24 * 60


def is_real_secret_key(key: str) -> bool:
    """True si `key` (ya sin espacios) sirve para firmar: no es de ejemplo ni es corta."""
    return key not in PLACEHOLDER_SECRET_KEYS and len(key) >= MIN_SECRET_KEY_LENGTH


class ApiSettings(BaseSettings):
    """Ajustes de la API. Fuera de desarrollo exige una clave secreta real."""

    model_config = SettingsConfigDict(env_file=(".env", "../../.env"), extra="ignore")

    api_env: str = DEFAULT_ENV
    api_cors_origins: str = "http://localhost:5173"
    api_secret_key: str = ""
    api_token_ttl_min: int = Field(default=DEFAULT_TOKEN_TTL_MIN, ge=1, le=MAX_TOKEN_TTL_MIN)
    # Commit con el que se construyó la imagen. El despliegue de los servidores lo compara con
    # `/health` para saber que ya corre la versión nueva (`infra/ciai/`).
    api_build: str = "dev"
    # [PROVISIONAL] (P-36): si el agricultor puede ajustar las reglas de alerta de sus fincas.
    # Apagado, solo el admin las edita: los umbrales salen de `umbrales.md` y un cambio sin
    # criterio puede callar una alerta. Lo decide la coordinación.
    api_alert_rules_farmers_can_edit: bool = False

    @model_validator(mode="after")
    def require_real_secret_outside_development(self) -> Self:
        """Falla al arrancar si `API_ENV` no es development y la clave falta o es de ejemplo."""
        if self.api_env.strip().lower() == DEVELOPMENT_ENV:
            return self
        if not is_real_secret_key(self.api_secret_key.strip()):
            raise ValueError(
                f"API_SECRET_KEY falta, es un valor de ejemplo o tiene menos de "
                f"{MIN_SECRET_KEY_LENGTH} caracteres, y API_ENV es {self.api_env!r}. "
                'Genera una con: python -c "import secrets; print(secrets.token_urlsafe(48))" '
                "y ponla en el .env del servidor."
            )
        return self

    @cached_property
    def signing_key(self) -> str:
        """Clave con la que se firman los tokens.

        Nunca es una clave de ejemplo ni una corta, tampoco en desarrollo: la de
        `.env.example` está publicada en el repositorio y con ella cualquiera armaría un
        token válido. En ese caso (solo posible en development, porque fuera de él la
        validación ya impidió arrancar) se inventa una por proceso.
        """
        key = self.api_secret_key.strip()
        if is_real_secret_key(key):
            return key
        logger.warning(
            "API_SECRET_KEY falta, es un valor de ejemplo o tiene menos de %d caracteres: "
            "los tokens se firman con una clave al azar de este proceso. Las sesiones se "
            "pierden al reiniciar la API y no sirven entre réplicas. En un servidor usa "
            "API_ENV=production y una clave real.",
            MIN_SECRET_KEY_LENGTH,
        )
        return secrets.token_urlsafe(48)

    @property
    def token_ttl(self) -> timedelta:
        return timedelta(minutes=self.api_token_ttl_min)

    @property
    def cors_origins(self) -> list[str]:
        """Orígenes permitidos por CORS, a partir de la lista separada por comas."""
        return [o.strip() for o in self.api_cors_origins.split(",") if o.strip()]


settings = ApiSettings()
