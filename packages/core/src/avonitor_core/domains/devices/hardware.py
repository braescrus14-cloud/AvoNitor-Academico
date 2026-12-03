"""Equipo de un nodo y cómo se calcula su salud para Sistema › Sensores (`GET /system/sensors`).

Todos los nodos llevan el mismo equipo del firmware (`firmware/sensor-node/README.md`): YL-100
para el suelo, DHT22 para el aire, la salida digital de una LDR para la luz y un relé para la
bomba. Mientras nadie registre los sensores de cada nodo en `sensors` y `sensor_status`, la
salud sale de la última lectura y del último estado del nodo, sin guardar nada.
"""

from dataclasses import dataclass

from .schemas import ActuatorHealth, LatestReading, SensorHealth

# El firmware lee y publica cada 60 s (`READ_INTERVAL_MS` en `include/defaults.h`). El ajuste
# `read_interval_s` del riego todavía no llega al nodo (`modelo-datos.md` §12).
READ_INTERVAL_S = 60
EXPECTED_READINGS_PER_HOUR = 3600 // READ_INTERVAL_S


@dataclass(frozen=True)
class NodeSensor:
    """Un sensor del nodo y la variable de `telemetry.v2` que lo delata."""

    key: str
    label: str
    model: str
    variable: str
    # `None` en la LDR: solo dice si hay luz, no mide una cantidad.
    unit: str | None


NODE_SENSORS = (
    NodeSensor("soil", "Humedad del suelo", "YL-100", "soil_moisture_pct", "%"),
    NodeSensor("dht22", "Temperatura y humedad", "DHT22", "air_temperature_c", "°C"),
    NodeSensor("ldr", "Luz", "LDR", "light_detected", None),
)
NODE_ACTUATORS = (("relay", "Relé de la bomba"),)


def sensor_health(online: bool, latest: LatestReading | None) -> list[SensorHealth]:
    """Estado de cada sensor: `offline` con el nodo desconectado; `no_data` si el nodo responde
    pero su última lectura está desactualizada o no trae la variable del sensor; `ok` si no.

    `value` es el último valor medido, también con el nodo desconectado; la luz no tiene valor.
    """
    sensors = []
    for sensor in NODE_SENSORS:
        measured = None if latest is None else getattr(latest, sensor.variable)
        if not online:
            status = "offline"
        elif latest is None or latest.stale or measured is None:
            status = "no_data"
        else:
            status = "ok"
        sensors.append(
            SensorHealth(
                key=sensor.key,
                label=sensor.label,
                model=sensor.model,
                value=None if sensor.unit is None else measured,
                unit=sensor.unit,
                status=status,
            )
        )
    return sensors


def actuator_health(online: bool) -> list[ActuatorHealth]:
    """El relé no informa su salud aparte: funciona si el nodo está en línea."""
    status = "ok" if online else "offline"
    return [ActuatorHealth(key=key, label=label, status=status) for key, label in NODE_ACTUATORS]
