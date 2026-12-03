"""Lleva cada mensaje MQTT al servicio del core que le toca. Sin reglas de negocio propias.

Es código síncrono: `main.py` lo corre en un hilo para no frenar la recepción de mensajes.
"""

import json
import logging
from collections.abc import Callable
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import ValidationError
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session

from avonitor_core.domains.devices.schemas import NodeRead, NodeStatusUpdate
from avonitor_core.domains.devices.service import DeviceService, NodeNotFoundError
from avonitor_core.domains.irrigation.schemas import CommandAck
from avonitor_core.domains.irrigation.service import IrrigationService, UnknownCommandError
from avonitor_core.domains.telemetry.schemas import (
    RejectedReadingCreate,
    RejectionReason,
    TelemetryReadingCreate,
)
from avonitor_core.domains.telemetry.service import TelemetryService
from avonitor_ingestor.alerting import raise_reading_alerts
from avonitor_ingestor.messages import (
    RANGE_ERROR_TYPES,
    IrrigationCommandV1,
    NodeStatusV1,
    TelemetryV2,
)
from avonitor_ingestor.retry import is_transient
from avonitor_ingestor.topics import is_contract_id, parse

log = logging.getLogger("avonitor.ingestor")


class RejectedMessageError(Exception):
    """Un mensaje de telemetría no pasa: se guarda en `rejected_readings` con su motivo."""

    def __init__(self, reason: RejectionReason, field: str | None, detail: str) -> None:
        super().__init__(detail)
        self.reason, self.field, self.detail = reason, field, detail


def peek(payload: bytes) -> dict[str, Any]:
    """Lee el JSON sin validarlo, solo para anotar `ts` y `schema` de un mensaje descartado."""
    try:
        data = json.loads(payload)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def classify(error: ValidationError) -> RejectedMessageError:
    """Traduce un error de validación al motivo de descarte que pide `rejected_readings`."""
    errors = error.errors()
    first = errors[0]
    field = ".".join(str(part) for part in first["loc"]) or None
    if first["type"] == "json_invalid":
        return RejectedMessageError("invalid_json", None, first["msg"])
    if all(e["type"] in RANGE_ERROR_TYPES for e in errors):
        return RejectedMessageError("out_of_range", field, first["msg"])
    return RejectedMessageError("schema_mismatch", field, first["msg"])


def parse_telemetry(payload: bytes, node: NodeRead) -> TelemetryV2:
    """Valida contra `telemetry.v2` y clasifica el error como pide `rejected_readings`."""
    try:
        message = TelemetryV2.model_validate_json(payload)
    except ValidationError as error:
        raise classify(error) from error
    if message.node_id != node.mqtt_node_id:
        detail = f"El mensaje dice {message.node_id!r} y el tópico {node.mqtt_node_id!r}"
        raise RejectedMessageError("node_mismatch", "node_id", detail)
    return message


def to_decimal(value: float | None) -> Decimal | None:
    # Por str() para que 38.5 quede 38.5 y no 38.5000000000000071...
    return None if value is None else Decimal(str(value))


def to_reading(
    message: TelemetryV2, node: NodeRead, received_at: datetime
) -> TelemetryReadingCreate:
    """Arma la lectura del core. Lanza `RejectedMessageError` si un valor no cabe en su columna.

    El contrato no acota `seq`, `battery_v` ni `rssi_dbm`, pero las columnas sí: el esquema
    del core lo revisa y el mensaje se descarta con motivo en vez de fallar en la base.
    """
    values = message.readings.model_dump()
    try:
        return TelemetryReadingCreate(
            node_id=node.id,
            observed_at=message.ts,
            received_at=received_at,
            seq=message.seq,
            soil_moisture_pct=to_decimal(values["soil_moisture_pct"]),
            soil_adc_raw=values["soil_adc_raw"],
            air_temperature_c=to_decimal(values["air_temperature_c"]),
            air_humidity_pct=to_decimal(values["air_humidity_pct"]),
            light_detected=values["light_detected"],
            sensors=message.sensors,
            battery_v=to_decimal(message.battery_v),
            rssi_dbm=message.rssi_dbm,
            schema_version=message.schema_,
        )
    except ValidationError as error:
        raise classify(error) from error


def refused_by_database(session: Session, error: DataError | IntegrityError) -> str:
    """Deshace la transacción que la base rechazó y dice qué error dio, sin copiar el dato.

    Un error de conexión no es del mensaje: se propaga para que `retry.py` lo reintente.
    """
    if is_transient(error):
        raise error
    session.rollback()
    return f"La base no aceptó el mensaje: {type(error.orig).__name__}"


class MessageHandler:
    """Recibe un mensaje ya separado del broker y lo entrega al core."""

    def __init__(self, session_factory: Callable[[], Session]) -> None:
        self.session_factory = session_factory

    def handle(self, topic: str, payload: bytes, received_at: datetime) -> str:
        """Procesa un mensaje y devuelve qué pasó con él, para el log y las pruebas."""
        try:
            farm_id, node_id, channel = parse(topic)
        except ValueError as error:
            log.warning("Descartado: %s", error)
            return "bad_topic"
        if not (is_contract_id(farm_id) and is_contract_id(node_id)):
            # Fuera del patrón no cabe en rejected_readings (`modelo-datos.md`): solo log.
            log.warning("Descartado: id fuera del contrato en %s", topic)
            return "bad_topic"
        with self.session_factory() as session:
            if channel == "telemetry":
                return self.telemetry(session, farm_id, node_id, payload, received_at)
            if channel == "status":
                return self.status(session, farm_id, node_id, payload, received_at)
            if channel == "cmd/irrigation/ack":
                return self.ack(session, farm_id, node_id, payload, received_at)
        log.info("Canal sin procesar en %s", topic)
        return "ignored"

    def telemetry(
        self, session: Session, farm_id: str, node_id: str, payload: bytes, received_at: datetime
    ) -> str:
        node: NodeRead | None = None
        try:
            node = DeviceService(session).resolve_node(farm_id, node_id)
            message = parse_telemetry(payload, node)
            reading = to_reading(message, node, received_at)
        except NodeNotFoundError as error:
            unknown = RejectedMessageError("unknown_node", None, str(error))
            return self.reject(session, farm_id, node_id, None, payload, received_at, unknown)
        except RejectedMessageError as error:
            return self.reject(session, farm_id, node_id, node, payload, received_at, error)
        try:
            outcome = TelemetryService(session).record_reading(reading)
        except (DataError, IntegrityError) as error:
            # Última barrera: un valor que los esquemas dejaron pasar y la base no. Se
            # descarta con motivo para que no se pierda sin rastro (RF-21).
            detail = refused_by_database(session, error)
            refused = RejectedMessageError("out_of_range", None, detail)
            return self.reject(session, farm_id, node_id, node, payload, received_at, refused)
        if outcome.duplicate:
            return "duplicate"
        # Solo quien la guardó revisa los umbrales: el otro ingestor recibe el mismo mensaje
        # y lo ve como duplicado.
        raise_reading_alerts(session, node.id, received_at)
        return "stored"

    def reject(
        self,
        session: Session,
        farm_id: str,
        node_id: str,
        node: NodeRead | None,
        payload: bytes,
        received_at: datetime,
        error: RejectedMessageError,
    ) -> str:
        """Guarda el descarte con lo que se pueda leer del mensaje (`ts` y `schema`)."""
        raw = peek(payload)
        ts, schema = raw.get("ts"), raw.get("schema")
        try:
            observed_at = datetime.fromisoformat(ts) if isinstance(ts, str) else None
        except ValueError:
            observed_at = None
        TelemetryService(session).reject_reading(
            RejectedReadingCreate(
                node_id=None if node is None else node.id,
                mqtt_farm_id=farm_id,
                mqtt_node_id=node_id,
                received_at=received_at,
                observed_at=observed_at,
                reason=error.reason,
                field=error.field,
                detail=error.detail,
                schema_version=schema if isinstance(schema, str) else None,
            )
        )
        log.warning(
            "Telemetría descartada de %s/%s (%s): %s", farm_id, node_id, error.reason, error.detail
        )
        return error.reason

    def status(
        self, session: Session, farm_id: str, node_id: str, payload: bytes, received_at: datetime
    ) -> str:
        try:
            node = DeviceService(session).resolve_node(farm_id, node_id)
            message = NodeStatusV1.model_validate_json(payload)
            # Dentro del try: un `firmware_version` o un `uptime_s` que no caben en su
            # columna son un estado inválido, no un error del ingestor.
            update = NodeStatusUpdate(
                online=message.online,
                firmware_version=message.firmware_version,
                uptime_s=message.uptime_s,
                valve_open=message.valve_open,
                observed_at=message.ts,
                received_at=received_at,
            )
        except (NodeNotFoundError, ValidationError) as error:
            # El estado no tiene tabla de descartes: se deja en el log con el error.
            log.warning("Estado descartado de %s/%s: %s", farm_id, node_id, error)
            return "status_rejected"
        try:
            DeviceService(session).update_status(node.id, update)
        except (DataError, IntegrityError) as error:
            detail = refused_by_database(session, error)
            log.warning("Estado descartado de %s/%s: %s", farm_id, node_id, detail)
            return "status_rejected"
        return "status_stored"

    def ack(
        self, session: Session, farm_id: str, node_id: str, payload: bytes, received_at: datetime
    ) -> str:
        """Entrega el ack de una orden al core, que actualiza su estado y cierra el riego."""
        try:
            node = DeviceService(session).resolve_node(farm_id, node_id)
            message = IrrigationCommandV1.model_validate_json(payload)
            if message.status is None:
                raise ValueError("El ack no trae status")
            ack = CommandAck(
                command_id=message.command_id,
                status=message.status,
                detail=message.detail,
                received_at=received_at,
            )
            IrrigationService(session).record_ack(node.id, ack)
        except (NodeNotFoundError, UnknownCommandError, ValueError) as error:
            # Un ack mal formado, de un nodo desconocido o de una orden ajena no cambia nada:
            # no hay tabla de descartes de acks, queda en el log con el motivo.
            log.warning("Ack descartado de %s/%s: %s", farm_id, node_id, error)
            return "ack_rejected"
        except (DataError, IntegrityError) as error:
            detail = refused_by_database(session, error)
            log.warning("Ack descartado de %s/%s: %s", farm_id, node_id, detail)
            return "ack_rejected"
        return "ack_stored"
