"""Hash de contraseñas con scrypt de la biblioteca estándar (`hashlib.scrypt`).

Se eligió scrypt para no sumar una dependencia: es una función de derivación con costo de
memoria, recomendada por OWASP para guardar contraseñas. El hash guarda sus parámetros, así
que se pueden subir más adelante sin invalidar los que ya existen.
"""

import base64
import hashlib
import hmac
import secrets

# Una de las combinaciones de igual fuerza del Password Storage Cheat Sheet de OWASP
# (N=2^14, r=8, p=5). Usa 16 MiB por hash en vez de los 128 MiB de N=2^17, p=1: así varios
# inicios de sesión a la vez no agotan la memoria de un servidor pequeño.
SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 5
SALT_BYTES = 16
KEY_BYTES = 32
# Techo de memoria que se le da a OpenSSL; un hash guardado con parámetros mayores falla.
MAX_MEMORY_BYTES = 64 * 1024 * 1024
ALGORITHM = "scrypt"


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode()


def _derive(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(
        password.encode(), salt=salt, n=n, r=r, p=p, maxmem=MAX_MEMORY_BYTES, dklen=KEY_BYTES
    )


def hash_password(password: str) -> str:
    """Devuelve `scrypt$N$r$p$sal$hash` (sal y hash en base64)."""
    salt = secrets.token_bytes(SALT_BYTES)
    key = _derive(password, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P)
    return f"{ALGORITHM}${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${_b64(salt)}${_b64(key)}"


def verify_password(password: str, stored: str) -> bool:
    """Compara en tiempo constante. Un hash con otro formato nunca coincide."""
    try:
        algorithm, n, r, p, salt, key = stored.split("$")
        if algorithm != ALGORITHM:
            return False
        expected = base64.b64decode(key)
        derived = _derive(password, base64.b64decode(salt), int(n), int(r), int(p))
    except ValueError:
        return False
    return hmac.compare_digest(derived, expected)
