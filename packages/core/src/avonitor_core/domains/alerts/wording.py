"""Cómo se dicen las alertas: frases claras para quien trabaja en la finca, sin términos técnicos.

Las alertas se redactan con plantillas propias, sin servicios externos: así todo lo que dicen
sale de los datos y se puede verificar. Cada una cuenta qué pasó, cuándo, qué significa para el
cultivo y qué hacer. Algunas frases tienen variantes para que los avisos no suenen repetidos; la
variante sale de un hash estable de la alerta, así que el mismo caso siempre se escribe igual.

Lo agronómico sale de `docs/agronomia/umbrales.md`; el diagnóstico de enfermedades queda fuera
del alcance de AvoNitor, así que los textos no lo hacen.

Funciones puras: no leen la base.
"""

import hashlib
from collections.abc import Sequence
from datetime import datetime

from avonitor_core.domains.irrigation.commands import FARM_TIMEZONE
from avonitor_core.utc import as_utc

MONTHS = (
    "ene.",
    "feb.",
    "mar.",
    "abr.",
    "may.",
    "jun.",
    "jul.",
    "ago.",
    "sep.",
    "oct.",
    "nov.",
    "dic.",
)
NOON = 12
SECONDS_PER_MINUTE = 60
MINUTES_PER_HOUR = 60


def pick(options: Sequence[str], *key: object) -> str:
    """Una de `options`, siempre la misma para la misma `key` (no usa `hash()`, que cambia en
    cada proceso de Python)."""
    digest = hashlib.sha256("|".join(map(str, key)).encode()).digest()
    return options[int.from_bytes(digest[:4], "big") % len(options)]


def moment_text(moment: datetime) -> str:
    """`el 25 de nov. a las 7:04 p. m.`, en la hora de la finca, como la muestra la web."""
    local = as_utc(moment).astimezone(FARM_TIMEZONE)
    hour = local.hour % NOON or NOON
    half = "a. m." if local.hour < NOON else "p. m."
    return f"el {local.day} de {MONTHS[local.month - 1]} a las {hour}:{local.minute:02d} {half}"


def plural(count: int, singular: str, many: str) -> str:
    """`1 hora`, `8 horas`."""
    return f"{count} {singular if count == 1 else many}"


def duration_words(seconds: int) -> str:
    """`5 minutos`, `1 hora y 30 minutos` o `90 segundos` si no son minutos exactos."""
    if seconds % SECONDS_PER_MINUTE:
        return plural(seconds, "segundo", "segundos")
    hours, minutes = divmod(seconds // SECONDS_PER_MINUTE, MINUTES_PER_HOUR)
    parts = [plural(hours, "hora", "horas")] if hours else []
    if minutes or not hours:
        parts.append(plural(minutes, "minuto", "minutos"))
    return " y ".join(parts)


# Regla de umbral: (variable, si la regla vigila que baje o que suba) → (qué pasó, qué hacer).
# `{node}`, `{value}`, `{limit}` y `{moment}` los llena `threshold_text`.
THRESHOLD_TEXTS = {
    ("soil_moisture_pct", "low"): (
        "El suelo junto a {node} se está secando: marcó {value} {moment}, por debajo del "
        "límite de {limit}.",
        (
            "Si no ha llovido, conviene regar o revisar que el riego automático esté encendido.",
            "Si no ha llovido, revise que el riego esté funcionando o programe uno.",
        ),
    ),
    ("soil_moisture_pct", "high"): (
        "El suelo junto a {node} está muy mojado: marcó {value} {moment}, por encima del "
        "límite de {limit}.",
        (
            "Evite regar por ahora. Si no llovió ni se regó, revise que no haya agua "
            "encharcada: el aguacate sufre cuando sus raíces se quedan sin aire.",
            "No hace falta regar. Si no llovió ni se regó, mire si hay charcos o una fuga: el "
            "encharcamiento ahoga las raíces del aguacate.",
        ),
    ),
    ("air_temperature_c", "high"): (
        "Hace calor junto a {node}: el aire llegó a {value} {moment}, por encima de {limit}.",
        (
            "Con calor las plantas pierden más agua y los frutos pequeños pueden caerse; esté "
            "pendiente de que el suelo no se seque.",
            "El calor fuerte estresa al aguacate y puede tumbar frutos pequeños; vigile la "
            "humedad del suelo en las próximas horas.",
        ),
    ),
    ("air_temperature_c", "low"): (
        "Hace frío junto a {node}: el aire bajó a {value} {moment}, por debajo de {limit}.",
        (
            "Si sigue bajando puede caer una helada; proteja las plantas jóvenes y no riegue "
            "mientras tanto.",
            "Hay riesgo de helada; cuide las plantas jóvenes y espere a que suba la temperatura "
            "para regar.",
        ),
    ),
    ("air_humidity_pct", "low"): (
        "El aire está muy seco junto a {node}: la humedad bajó a {value} {moment}, por debajo "
        "de {limit}.",
        (
            "Con aire seco hojas y frutos pierden agua más rápido; vigile la humedad del suelo.",
            "El aire seco deshidrata hojas y frutos; esté atento a que el suelo no se seque.",
        ),
    ),
    ("air_humidity_pct", "high"): (
        "El aire está muy húmedo junto a {node}: la humedad llegó a {value} {moment}, por "
        "encima de {limit}.",
        (
            "Con el aire así de húmedo el suelo tardará más en secarse; tenga eso en cuenta "
            "antes de regar.",
        ),
    ),
}


def threshold_text(
    metric: str, falling: bool, node: str, value: str, limit: str, moment: datetime, key: object
) -> str:
    """El texto de una regla de umbral que se cruzó. `falling` es si la regla vigila que la
    variable baje (`<`, `<=`). Una variable sin texto propio usa uno general."""
    seen, advice = THRESHOLD_TEXTS.get(
        (metric, "low" if falling else "high"),
        ("La lectura de {node} marcó {value} {moment}, fuera del límite de {limit}.", ("",)),
    )
    filled = seen.format(node=node, value=value, limit=limit, moment=moment_text(moment))
    return f"{filled} {pick(advice, key, metric)}".strip()
