"""Conectar un nodo nuevo (ADR 0014): el código de conexión y la prueba en vivo.

El código lleva todo lo que el portal del nodo pedía campo por campo (servidor, puerto, usuario,
contraseña, ids y el certificado de la CA), para pegarlo de una vez desde el celular. La
contraseña es nueva en cada código y no se guarda en ningún lado: se escribe una vez en el broker
(consola de EMQX) y viaja solo dentro del código.

La prueba en vivo dice, paso a paso, si el nodo ya se conectó, si llegó su primera lectura, si sus
sensores responden y cómo está la señal, con qué revisar cuando algo falla.
"""

import base64
import secrets
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from avonitor_core.config import CoreSettings, settings
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.telemetry.schemas import RejectedReadingRead
from avonitor_core.domains.telemetry.service import TelemetryService
from avonitor_core.utc import as_utc

from . import hardware
from .schemas import (
    ConnectionCheck,
    ConnectionCodeRead,
    ConnectionStep,
    LatestReading,
    NodeOverview,
)
from .service import DeviceService, NodeNotFoundError

# Versión del formato: el firmware rechaza un prefijo que no conoce (`connection_code.h`).
CODE_PREFIX = "AVN1."
# 24 bytes al azar → 32 caracteres base64url: caben en los 64 del portal (`node_config.h`).
PASSWORD_BYTES = 24
# MQTT sobre TLS (ADR 0011). El firmware activa TLS con este puerto (`usesTls`).
TLS_PORT = 8883
# [PROVISIONAL] Niveles de señal Wi-Fi de uso común en el sector: desde -67 dBm la conexión es
# estable; por debajo de -80 dBm se cortan los mensajes. Se ajustan con lo medido en la finca.
RSSI_GOOD_DBM = -67
RSSI_WEAK_DBM = -80
# Sin `since`, una lectura o un descarte cuentan si son de los últimos 5 min (como RF-08).
RECENT_WINDOW = timedelta(minutes=5)

# Por qué el ingestor descartó un mensaje (`REJECTION_REASONS` de telemetry), dicho para quien
# está en el campo con el nodo.
REJECTION_TEXT = {
    "invalid_json": "el mensaje no es JSON válido",
    "schema_mismatch": "el mensaje no sigue el contrato telemetry.v2 (¿firmware viejo?)",
    "out_of_range": "un valor está fuera de rango",
    "unknown_node": "el servidor no reconoce el nodo: revise los ids de la finca y del nodo",
    "node_mismatch": "el id del mensaje no coincide con el del tópico",
}


class ConnectionNotConfiguredError(RuntimeError):
    """El servidor no tiene los datos del broker de los nodos (`NODE_MQTT_*` en `.env`)."""


def encode_connection_code(
    host: str,
    port: int,
    username: str,
    password: str,
    farm_id: str,
    node_id: str,
    ca_cert: str,
) -> str:
    """Arma el código: `AVN1.` + base64url sin relleno de los campos separados por saltos de
    línea, en este orden y con el PEM al final (es lo único que puede traer saltos de línea).

    Base64 para que el portapapeles del celular no corte ni cambie nada al pegarlo.
    """
    text = "\n".join([host, str(port), username, password, farm_id, node_id, ca_cert])
    return CODE_PREFIX + base64.urlsafe_b64encode(text.encode()).decode().rstrip("=")


class NodeConnectionService:
    """Prepara el código de conexión de un nodo y revisa si ya se conectó."""

    def __init__(self, session: Session, config: CoreSettings = settings) -> None:
        self.devices = DeviceService(session)
        self.farms = FarmService(session)
        self.telemetry = TelemetryService(session)
        self.config = config

    def prepare(self, mqtt_farm_id: str, mqtt_node_id: str, now: datetime) -> ConnectionCodeRead:
        """Un código nuevo para ese nodo, con una contraseña nueva. El usuario del broker es el
        id del nodo (ADR 0011). Lanza `NodeNotFoundError` y `ConnectionNotConfiguredError`."""
        host = self.config.node_mqtt_host.strip()
        port = self.config.node_mqtt_port
        ca_cert = self.config.node_mqtt_ca_cert.strip()
        if not host:
            raise ConnectionNotConfiguredError(
                "Falta NODE_MQTT_HOST en el servidor: el host del broker de los nodos"
            )
        tls = port == TLS_PORT
        if tls and not ca_cert:
            raise ConnectionNotConfiguredError(
                "Falta NODE_MQTT_CA_CERT en el servidor: el puerto 8883 usa TLS y el nodo "
                "necesita el certificado de la CA del broker"
            )
        node = self.devices.resolve_node(mqtt_farm_id, mqtt_node_id)
        password = secrets.token_urlsafe(PASSWORD_BYTES)
        code = encode_connection_code(
            host,
            port,
            node.mqtt_node_id,
            password,
            mqtt_farm_id,
            node.mqtt_node_id,
            ca_cert if tls else "",
        )
        return ConnectionCodeRead(
            node_id=node.mqtt_node_id,
            farm_id=mqtt_farm_id,
            username=node.mqtt_node_id,
            password=password,
            broker_host=host,
            broker_port=port,
            tls=tls,
            code=code,
            prepared_at=now,
        )

    def check(
        self, mqtt_farm_id: str, mqtt_node_id: str, since: datetime | None, now: datetime
    ) -> ConnectionCheck:
        """Prueba en vivo del nodo. Con `since` (cuando se preparó el código) solo cuenta lo que
        llegó después; sin él, lo de los últimos 5 min. Lanza `NodeNotFoundError`."""
        farm = self.farms.get_farm(mqtt_farm_id)
        overview = next(
            (
                item
                for item in self.devices.node_overviews([farm], now)
                if item.node_id == mqtt_node_id
            ),
            None,
        )
        if overview is None:
            raise NodeNotFoundError(f"Nodo desconocido {mqtt_farm_id}/{mqtt_node_id}")
        start = as_utc(since) if since is not None else now - RECENT_WINDOW
        seen = overview.last_seen_at is not None and overview.last_seen_at >= start
        server = _server_step(overview.online and seen)
        reading = overview.latest_reading
        fresh = reading if reading is not None and reading.ts >= start else None
        rejection = self.telemetry.latest_rejection(mqtt_farm_id, mqtt_node_id, start)
        steps = [
            server,
            _reading_step(fresh, server.status == "ok", rejection),
            _sensors_step(overview, fresh),
            _signal_step(fresh, overview.rssi_dbm),
        ]
        statuses = {step.status for step in steps}
        overall = "problem" if "problem" in statuses else "ok" if statuses == {"ok"} else "waiting"
        return ConnectionCheck(
            node_id=overview.node_id,
            status=overall,
            steps=steps,
            last_seen_at=overview.last_seen_at,
            rssi_dbm=overview.rssi_dbm if fresh is not None else None,
        )


def _server_step(connected: bool) -> ConnectionStep:
    if connected:
        return ConnectionStep(
            key="server",
            label="Conexión con el servidor",
            status="ok",
            detail="El nodo está conectado al servidor de AvoNitor.",
        )
    return ConnectionStep(
        key="server",
        label="Conexión con el servidor",
        status="waiting",
        detail=(
            "Esperando al nodo. Cuando se conecta, su LED queda encendido fijo. Si parpadea "
            "rápido, revise que el Wi-Fi sea de 2,4 GHz, su contraseña y el código pegado."
        ),
    )


def _reading_step(
    fresh: LatestReading | None, connected: bool, rejection: RejectedReadingRead | None
) -> ConnectionStep:
    label = "Primera lectura"
    if fresh is not None:
        return ConnectionStep(
            key="reading", label=label, status="ok", detail="Llegó una lectura del nodo."
        )
    if rejection is not None:
        reason = REJECTION_TEXT.get(rejection.reason, rejection.reason)
        field = f" ({rejection.field})" if rejection.field else ""
        return ConnectionStep(
            key="reading",
            label=label,
            status="problem",
            detail=f"El servidor descartó un mensaje del nodo: {reason}{field}.",
        )
    detail = (
        "El nodo mide cada minuto. Si no llega en 2 min, la red debe dejar salir la hora de "
        "internet (NTP, puerto UDP 123): sin hora, el nodo guarda las lecturas y espera."
        if connected
        else "Llega cuando el nodo se conecte."
    )
    return ConnectionStep(key="reading", label=label, status="waiting", detail=detail)


def _sensors_step(overview: NodeOverview, fresh: LatestReading | None) -> ConnectionStep:
    label = "Sensores"
    if fresh is None:
        return ConnectionStep(
            key="sensors", label=label, status="waiting", detail="Se revisan con la lectura."
        )
    silent = [
        sensor.label
        for sensor in hardware.sensor_health(overview.online, fresh)
        if sensor.status != "ok"
    ]
    if silent:
        return ConnectionStep(
            key="sensors",
            label=label,
            status="problem",
            detail=f"Sin dato de: {', '.join(silent)}. Revise sus cables y su pin.",
        )
    return ConnectionStep(
        key="sensors", label=label, status="ok", detail="Suelo, aire y luz responden."
    )


def _signal_step(fresh: LatestReading | None, rssi_dbm: int | None) -> ConnectionStep:
    label = "Señal Wi-Fi"
    if fresh is None or rssi_dbm is None:
        return ConnectionStep(
            key="signal", label=label, status="waiting", detail="Se mide con la lectura."
        )
    if rssi_dbm >= RSSI_GOOD_DBM:
        return ConnectionStep(
            key="signal", label=label, status="ok", detail=f"Buena ({rssi_dbm} dBm)."
        )
    if rssi_dbm >= RSSI_WEAK_DBM:
        return ConnectionStep(
            key="signal",
            label=label,
            status="ok",
            detail=f"Regular ({rssi_dbm} dBm): funciona, pero con lluvia o follaje puede cortarse.",
        )
    return ConnectionStep(
        key="signal",
        label=label,
        status="problem",
        detail=f"Débil ({rssi_dbm} dBm): acerque el nodo al router o ponga un repetidor.",
    )
