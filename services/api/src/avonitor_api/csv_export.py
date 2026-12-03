"""Respuestas en CSV de la API (datasets y reportes).

Un mismo formato para todas las descargas, pensado para abrirlas directo en `pandas` o en una
hoja de cálculo: lo que no llegó queda vacío (nunca `0`), los sí/no van como `1` y `0` y las
fechas en ISO 8601 UTC con `Z`.
"""

import csv
import io
import re
from collections.abc import Iterable, Sequence
from datetime import datetime

from fastapi import Response

CSV_MEDIA_TYPE = "text/csv; charset=utf-8"

# Cada tramo de lo que no es letra, número o punto (guiones incluidos) queda en un solo `-` en
# el nombre del archivo: el título de un reporte lo escribe una persona y no debe romper la
# cabecera ni dejar `--`.
_UNSAFE_NAME = re.compile(r"[^A-Za-z0-9.]+")
# Con estos caracteres al inicio, Excel, LibreOffice y Google Sheets leen la celda como una
# fórmula (inyección CSV, OWASP). Los nombres de nodo, lote o reporte los escribe una persona.
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def csv_text(header: Sequence[str], rows: Iterable[Sequence[object]]) -> str:
    """El CSV con `header` y una línea por fila, con saltos `\n`."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    for row in rows:
        writer.writerow([cell(value) for value in row])
    return buffer.getvalue()


def cell(value: object) -> str:
    """Un valor como texto del CSV; un texto que la hoja de cálculo tomaría por fórmula va
    con un apóstrofo delante."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, datetime):
        return value.isoformat().replace("+00:00", "Z")
    if isinstance(value, str) and value.startswith(_FORMULA_START):
        # Un apóstrofo delante hace que la hoja de cálculo lo muestre como texto. Solo a los
        # textos: un número negativo como -2.5 se deja tal cual.
        return f"'{value}"
    return str(value)


def csv_download(text: str, filename: str) -> Response:
    """La respuesta que el navegador guarda como archivo `filename` (saneado)."""
    safe = _UNSAFE_NAME.sub("-", filename).strip("-") or "avonitor.csv"
    return Response(
        text,
        media_type=CSV_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{safe}"'},
    )
