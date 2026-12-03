"""Catálogo de componentes que puede llevar el kit de un nodo y sus especificaciones.

Las especificaciones salen del firmware (`firmware/sensor-node/include/pins.h` y su README)
y del contrato `telemetry.v2`; el rango y la precisión del DHT22 son los de su hoja de datos.
Cambiar un pin aquí no cambia el nodo: el firmware es la fuente de verdad del cableado.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class KitComponent:
    """Un sensor del catálogo. `key` es la base de `sensors.sensor_key`; con más de una unidad
    en el nodo se numera (`soil_1`, `soil_2`)."""

    model: str
    key: str
    label: str
    sensor_type: str
    unit: str
    max_per_node: int
    specs: tuple[tuple[str, str], ...]


CATALOG = (
    KitComponent(
        model="YL-100",
        key="soil",
        label="Humedad del suelo",
        sensor_type="soil_moisture",
        unit="%",
        # `telemetry.v2` admite varias sondas del mismo tipo en `sensors`; dos por nodo es el
        # tope que se ha pensado para el aguacate [PROVISIONAL].
        max_per_node=2,
        specs=(
            ("Señal", "Analógica al ADC del ESP32 (12 bits)"),
            ("Pin", "GPIO 34"),
            ("Rango", "0–100 % (calibrado en include/defaults.h)"),
            ("Dato crudo", "soil_adc_raw, para recalcular si cambia la calibración"),
        ),
    ),
    KitComponent(
        model="DHT22",
        key="air",
        label="Temperatura y humedad del aire",
        sensor_type="air",
        unit="°C · % HR",
        max_per_node=1,
        specs=(
            ("Señal", "Digital de un hilo"),
            ("Pin", "GPIO 4"),
            ("Rango", "−40 a 80 °C · 0–100 % HR (hoja de datos)"),
            ("Precisión", "±0,5 °C · ±2–5 % HR (hoja de datos)"),
        ),
    ),
    KitComponent(
        model="LDR",
        key="light",
        label="Luz",
        sensor_type="light",
        unit="sí/no",
        max_per_node=1,
        specs=(
            ("Señal", "Salida digital DO del módulo, activa en bajo"),
            ("Pin", "GPIO 16"),
            ("Rango", "Hay luz o no; el umbral lo fija el potenciómetro, no mide lux"),
        ),
    ),
)

BY_MODEL = {component.model: component for component in CATALOG}
# Posición de cada modelo en el catálogo: los sensores se muestran en ese orden.
CATALOG_ORDER = {component.model: index for index, component in enumerate(CATALOG)}

# Kit con que salen todos los nodos del firmware actual: se usa mientras no se defina otro.
DEFAULT_KIT = (("YL-100", 1), ("DHT22", 1), ("LDR", 1))


def sensor_keys(component: KitComponent, count: int) -> list[str]:
    """Claves de `sensors.sensor_key` para `count` unidades: sin número si es una sola."""
    if count == 1:
        return [component.key]
    return [f"{component.key}_{index}" for index in range(1, count + 1)]


class InvalidKitError(ValueError):
    """El kit pide un modelo que no está en el catálogo o más unidades de las que caben."""


def plan_kit(items: list[tuple[str, int]]) -> list[tuple[str, KitComponent]]:
    """Clave y componente de cada sensor del kit, en el orden del catálogo.

    Lanza `InvalidKitError` con un modelo desconocido o más unidades que `max_per_node`.
    """
    counts = dict(items)
    for model, count in counts.items():
        component = BY_MODEL.get(model)
        if component is None:
            raise InvalidKitError(f"El modelo {model!r} no está en el catálogo de componentes")
        if count > component.max_per_node:
            raise InvalidKitError(
                f"Un nodo lleva como mucho {component.max_per_node} {model}; se pidieron {count}"
            )
    return [
        (key, component)
        for component in CATALOG
        if component.model in counts
        for key in sensor_keys(component, counts[component.model])
    ]


def items_of(models: list[str]) -> list[tuple[str, int]]:
    """Modelo y cantidad, en el orden del catálogo, a partir de los modelos de los sensores
    activos del nodo (uno por sensor). Un modelo que ya no está en el catálogo se conserva al
    final para no esconderlo."""
    known = [c.model for c in CATALOG if c.model in models]
    unknown = sorted({model for model in models if model not in BY_MODEL})
    return [(model, models.count(model)) for model in known + unknown]
