"""Tokens de acceso: JWT firmados con HMAC-SHA256, escritos con la biblioteca estándar.

No se usa PyJWT para no sumar una dependencia por dos funciones. Solo se acepta `HS256`:
un token que diga `none` u otro algoritmo se rechaza antes de mirar la firma.
"""

import base64
import hashlib
import hmac
import json
import uuid
from datetime import datetime, timedelta

ALGORITHM = "HS256"
_HEADER = {"alg": ALGORITHM, "typ": "JWT"}


class InvalidTokenError(ValueError):
    """El token está mal formado, alterado, firmado con otra clave o vencido."""


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _b64decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(signing_input: str, key: str) -> str:
    return _b64encode(hmac.new(key.encode(), signing_input.encode(), hashlib.sha256).digest())


def _json_part(data: dict) -> str:
    return _b64encode(json.dumps(data, separators=(",", ":")).encode())


def create_access_token(user_id: uuid.UUID, key: str, ttl: timedelta, now: datetime) -> str:
    """Token para `user_id` que vence `ttl` después de `now`."""
    payload = {
        "sub": str(user_id),
        "iat": int(now.timestamp()),
        "exp": int((now + ttl).timestamp()),
    }
    signing_input = f"{_json_part(_HEADER)}.{_json_part(payload)}"
    return f"{signing_input}.{_sign(signing_input, key)}"


def decode_access_token(token: str, key: str, now: datetime) -> uuid.UUID:
    """Devuelve el usuario del token o lanza `InvalidTokenError` (sin decir el motivo exacto)."""
    try:
        header_part, payload_part, signature = token.split(".")
        header = json.loads(_b64decode(header_part))
        if header != _HEADER:
            raise InvalidTokenError("Algoritmo o cabecera no admitidos")
        expected = _sign(f"{header_part}.{payload_part}", key)
        if not hmac.compare_digest(signature, expected):
            raise InvalidTokenError("Firma inválida")
        payload = json.loads(_b64decode(payload_part))
        if int(payload["exp"]) <= now.timestamp():
            raise InvalidTokenError("Token vencido")
        return uuid.UUID(payload["sub"])
    except InvalidTokenError:
        raise
    except (ValueError, KeyError, TypeError) as error:
        # Base64 o JSON roto, partes que faltan o `sub` que no es un UUID.
        raise InvalidTokenError("Token mal formado") from error
