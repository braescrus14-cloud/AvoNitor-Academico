"""Calibración de la sonda del suelo (YL-100): del ADC crudo al porcentaje (ADR 0015).

Funciones puras: no leen la base. La fórmula es la del firmware (`soilMoisturePct` en
`firmware/sensor-node/src/sensors/sensor_math.cpp`), así que un nodo con la calibración de
fábrica da el mismo porcentaje aquí y en el nodo.
"""

import math
from collections.abc import Sequence
from decimal import Decimal

# Valores de fábrica del firmware (`include/defaults.h`, `docs/hardware/README.md`): sonda al
# aire y sonda en agua, medidos con el primer YL-100. Son el punto de partida de cada nodo.
FIRMWARE_DRY_ADC = 4095
FIRMWARE_WET_ADC = 1639
# El ADC es de 12 bits. En 4095 está la sonda suelta o al aire: no dice nada del suelo mojado.
ADC_MAX = 4095
# Piso del punto mojado aprendido: el suelo más mojado medido en laboratorio leyó 509 (21-11,
# `nodo-lab-01`); por debajo de 400 suele ser un corto o agua con sales (fertirriego), no
# humedad, y aprenderlo haría leer todo el suelo más seco y regar de más [PROVISIONAL].
MIN_LEARNED_WET_ADC = 400
# Distancia mínima entre seco y mojado: con menos, un ruido de ±20 de ADC movería el
# porcentaje varios puntos y la lectura no serviría [PROVISIONAL, por medir en campo].
MIN_SPAN_ADC = 500
# Ajuste automático del punto mojado (ADR 0015):
# - mira 14 días: un riego o una lluvia caben de sobra, y una sonda cambiada hace un mes no pesa;
LEARN_WINDOW_DAYS = 14
# - con al menos una hora de lecturas (una por minuto) fuera de 4095, para no aprender de unas
#   pocas lecturas sueltas;
MIN_SAMPLES = 60
# - usa el percentil 1 (lo más mojado sostenido), no el mínimo, para que un pico de ruido no lo
#   arrastre;
WET_PERCENTILE = 1
# - y solo lo mueve si baja al menos esto: un cambio menor no se nota en el porcentaje y
#   recalcular el histórico cada 30 min por eso sobraría.
MIN_WET_STEP_ADC = 20
PCT_DECIMALS = 2


def soil_pct(adc: int, dry_adc: int, wet_adc: int) -> Decimal:
    """El porcentaje de humedad de un ADC, recortado a 0-100 y con 2 decimales (`NUMERIC(5,2)`).

    Más ADC es más seco. Lanza `ValueError` si `dry_adc` no está por encima de `wet_adc`.
    """
    if dry_adc <= wet_adc:
        raise ValueError(f"El ADC seco ({dry_adc}) debe ser mayor que el mojado ({wet_adc})")
    pct = (dry_adc - adc) * 100 / (dry_adc - wet_adc)
    return round(Decimal(str(min(100.0, max(0.0, pct)))), PCT_DECIMALS)


def learned_wet_adc(adcs: Sequence[int], current_wet: int, dry_adc: int) -> int | None:
    """El punto mojado nuevo, o `None` si el actual sirve.

    Solo baja: si el suelo se mojó más de lo que dice la calibración, todo eso se leería como
    100 %. Que una sonda no llegue a mojarse tanto no sube el punto mojado (sería estirar
    cualquier suelo seco hasta 100 %). Descarta 4095 (sonda suelta) y lo que queda por debajo de
    `MIN_LEARNED_WET_ADC` (un corto), y respeta `MIN_SPAN_ADC`.
    """
    seen = sorted(adc for adc in adcs if MIN_LEARNED_WET_ADC <= adc < ADC_MAX)
    if len(seen) < MIN_SAMPLES:
        return None
    index = max(0, math.ceil(len(seen) * WET_PERCENTILE / 100) - 1)
    candidate = seen[index]
    if current_wet - candidate < MIN_WET_STEP_ADC or dry_adc - candidate < MIN_SPAN_ADC:
        return None
    return candidate
