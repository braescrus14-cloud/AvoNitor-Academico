"""Segunda capa contra la fuerza bruta: fallos de inicio de sesión por correo, en memoria.

La primera es nginx (`apps/web/nginx.conf.template`), que limita por IP. Esta frena a quien
prueba contraseñas contra una misma cuenta desde muchas IP, y se consulta antes de calcular
scrypt, así que un correo bloqueado no gasta CPU. Vive en la memoria del proceso: con dos
réplicas cada una lleva su cuenta (el límite efectivo es el doble) y se olvida al reiniciar.
Por eso complementa a nginx y no lo reemplaza.

El precio: cualquiera puede bloquear por `WINDOW_S` el correo de otro fallando a propósito.
Se acepta porque el bloqueo es corto y no revela si la cuenta existe (cuenta igual los
fallos de un correo que no está registrado).
"""

import math
import threading
from collections import OrderedDict, deque

# 10 fallos en 15 min: holgado para quien se equivoca escribiendo y, con nginx dejando 5 por
# minuto por IP, deja ~40 intentos por hora y por cuenta en vez de cientos.
MAX_FAILURES = 10
WINDOW_S = 15 * 60
# Tope de correos recordados: un atacante que prueba correos al azar no agota la memoria.
# Al pasarlo se olvida el que lleva más tiempo sin fallar.
MAX_TRACKED_EMAILS = 10_000


class LoginThrottle:
    """Cuenta los fallos recientes de cada correo. Seguro entre hilos (rutas `def`)."""

    def __init__(
        self,
        max_failures: int = MAX_FAILURES,
        window_s: float = WINDOW_S,
        max_tracked: int = MAX_TRACKED_EMAILS,
    ) -> None:
        self._max_failures = max_failures
        self._window_s = window_s
        self._max_tracked = max_tracked
        self._failures: OrderedDict[str, deque[float]] = OrderedDict()
        self._lock = threading.Lock()

    def retry_after_s(self, email: str, now: float) -> int:
        """Segundos que faltan para que `email` pueda intentar de nuevo; 0 si ya puede."""
        with self._lock:
            # `get` y no `setdefault`: consultar un correo no debe ocupar memoria.
            failures = self._failures.get(email)
            if failures is None or len(self._expire(failures, now)) < self._max_failures:
                return 0
            return max(1, math.ceil(failures[0] + self._window_s - now))

    def record_failure(self, email: str, now: float) -> None:
        """Anota un intento fallido de `email` en el instante `now` (segundos monotónicos)."""
        with self._lock:
            self._expire(self._failures.setdefault(email, deque()), now).append(now)
            self._failures.move_to_end(email)
            while len(self._failures) > self._max_tracked:
                self._failures.popitem(last=False)

    def reset(self, email: str) -> None:
        """Olvida los fallos de `email` tras un inicio de sesión correcto."""
        with self._lock:
            self._failures.pop(email, None)

    def _expire(self, failures: deque[float], now: float) -> deque[float]:
        """Quita de `failures` los fallos que ya salieron de la ventana y la devuelve."""
        while failures and failures[0] <= now - self._window_s:
            failures.popleft()
        return failures
