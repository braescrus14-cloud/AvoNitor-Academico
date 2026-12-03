"""Números para lo que sale del core hacia JSON."""

from decimal import Decimal


def as_float(value: Decimal | None) -> float | None:
    """Pasa un `Decimal` de la base a número.

    Pydantic escribe un `Decimal` en JSON como texto, y la web espera números
    (`datos-api.md`). La precisión de las columnas (dos decimales) cabe en un float.
    """
    return None if value is None else float(value)
