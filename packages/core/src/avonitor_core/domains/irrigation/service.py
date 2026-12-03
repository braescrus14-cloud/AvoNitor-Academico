"""Casos de uso del riego que necesita la recomendación: modelos, análisis, ajustes y órdenes.

El envío de las órdenes por MQTT y el registro de los acks los hace el ingestor (ADR 0008).
"""

import logging
import uuid
from collections.abc import Callable, Collection, Sequence
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from avonitor_core.domains.devices.schemas import NodeRead
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.telemetry.service import TelemetryService
from avonitor_core.domains.weather.service import FORECAST_HOURS, WeatherService
from avonitor_core.integrations import inference
from avonitor_core.integrations.inference import InferenceError, IrrigationPrediction, QualityCheck
from avonitor_core.numbers import as_float
from avonitor_core.utc import as_utc

from . import automatic, commands, dataset, history, inputs, model_card, quality, recommendation
from .models import (
    HAND_WATERING_MAX_DURATION_MIN,
    AiModel,
    HandWatering,
    IrrigationCommand,
    IrrigationCommandEvent,
    IrrigationNodeSettings,
    Recommendation,
)
from .repository import IrrigationRepository
from .schemas import (
    MAX_DURATION_S,
    ActiveCommand,
    AiModelCreate,
    AiModelRead,
    AnalysisTotals,
    CommandAck,
    CommandCreate,
    CommandRead,
    CommandTotals,
    HandWateringCreate,
    HandWateringRead,
    IrrigationHour,
    ModelCardRead,
    NodeIrrigationStatus,
    NodeSettingsRead,
    NodeSettingsUpdate,
    RecommendationBatch,
    RecommendationCreate,
    RecommendationQualityRead,
    RecommendationRead,
    Trigger,
)

logger = logging.getLogger(__name__)

# Tarea del modelo de riego en `ai_models.name`; otras tareas (plagas) tendrán la suya.
IRRIGATION_MODEL = "irrigation"
# Ajustes de un nodo sin fila en `irrigation_node_settings`: los `server_default` de la tabla
# (`modelo-datos.md`; 45 % sale de `umbrales.md` §4 y 60 s de RNF-11).
DEFAULT_AUTOMATIC_MODE = False
DEFAULT_MAX_DURATION_S = 3600
DEFAULT_SOIL_MOISTURE_TRIGGER_PCT = 45.0
DEFAULT_READ_INTERVAL_S = 60
# [PROVISIONAL] Plazo de una orden sin respuesta (ADR 0008): sin enviar desde que se emitió, o
# sin ack desde que se envió. El nodo responde el ack al recibirla (QoS 1); dos minutos cubren
# una reconexión corta del Wi-Fi sin que un riego pedido salga mucho después de pedirlo.
ORDER_TIMEOUT = timedelta(minutes=2)
# `ml/` mira el riego de las últimas 168 h como mucho (`hours_since_irrigation`); un mes deja
# margen sin permitir consultas que recorran todo el historial.
MAX_HISTORY_RANGE = timedelta(days=31)


class ModelNotFoundError(LookupError):
    """No existe el modelo pedido."""


class DuplicateModelError(ValueError):
    """Ya hay un modelo con ese nombre y versión: una versión no se reemplaza."""


class InvalidRecommendationError(ValueError):
    """La recomendación no corresponde al modelo que dice usar."""


class InvalidCommandError(ValueError):
    """La orden no cumple las salvaguardas del riego."""


class CommandConflictError(RuntimeError):
    """La orden no se puede cumplir ahora: el nodo está desconectado o ya está regando."""


class UnknownCommandError(LookupError):
    """El ack no corresponde a una orden de ese nodo."""


class InvalidRangeError(ValueError):
    """El rango de horas pedido está vacío o es demasiado largo."""


# Un riego a mano se anota el mismo día o pocos días después. Uno de hace meses cambiaría la
# serie que ya vio el modelo y el dataset de entrenamiento sin que nadie lo note.
HAND_WATERING_MAX_AGE = timedelta(days=7)


class InvalidHandWateringError(ValueError):
    """El riego a mano no se puede guardar: se hizo en el futuro."""


class HandWateringNotFoundError(LookupError):
    """No existe el riego a mano, o es de una finca que la persona no ve."""


class HandWateringForbiddenError(PermissionError):
    """La persona ve el riego a mano, pero no lo anotó ella ni es `admin`."""


class IrrigationService:
    """Única puerta de entrada al dominio irrigation."""

    def __init__(
        self,
        session: Session,
        predict: Callable[[dict], IrrigationPrediction] | None = None,
        check_quality: Callable[[dict], QualityCheck] | None = None,
    ) -> None:
        self.session = session
        self.repository = IrrigationRepository(session)
        # Se recibe para que las pruebas no llamen a la inferencia; se busca en el módulo al
        # crear el servicio para que una prueba de la API también pueda reemplazarlo.
        self.predict = predict or inference.predict_irrigation
        self.check_quality = check_quality or inference.check_reading_quality
        # Los otros dominios se leen por su servicio (`dominios.md`: irrigation → telemetry,
        # weather, devices).
        self.devices = DeviceService(session)
        self.telemetry = TelemetryService(session)
        self.weather = WeatherService(session)

    def register_model(self, data: AiModelCreate, activate: bool = True) -> AiModelRead:
        """Guarda una versión nueva y, si `activate`, la deja como la vigente de su tarea."""
        if self.repository.find_model(data.name, data.version) is not None:
            raise DuplicateModelError(f"El modelo {data.name} {data.version} ya está registrado")
        model = AiModel(**data.model_dump(), is_active=False)
        self.repository.add(model)
        self.repository.flush()
        if activate:
            return self._activate(model)
        self.repository.save()
        return AiModelRead.model_validate(model)

    def activate_model(self, model_id: uuid.UUID) -> AiModelRead:
        """Deja `model_id` como el modelo vigente de su tarea y desactiva el anterior."""
        model = self.repository.get_model(model_id)
        if model is None:
            raise ModelNotFoundError(f"No existe el modelo {model_id}")
        return self._activate(model)

    def active_model(self, name: str = IRRIGATION_MODEL) -> AiModelRead | None:
        model = self.repository.active_model(name)
        return None if model is None else AiModelRead.model_validate(model)

    def model_card(self, now: datetime) -> ModelCardRead | None:
        """Ficha del modelo de riego vigente con la próxima ejecución programada
        (`model_card.py`), o `None` si no hay modelo vigente."""
        model = self.active_model()
        if model is None:
            return None
        last_run_at = self.repository.last_recommendation_at("automatic")
        return model_card.model_card(model, last_run_at, now)

    def record_recommendation(
        self, data: RecommendationCreate, now: datetime
    ) -> RecommendationRead:
        """Guarda un análisis. Con modelo, `inputs` trae exactamente sus features."""
        model = None
        if data.model_id is not None:
            model = self.repository.get_model(data.model_id)
            if model is None:
                raise ModelNotFoundError(f"No existe el modelo {data.model_id}")
            if set(data.inputs) != set(model.features):
                missing = sorted(set(model.features) - set(data.inputs))
                extra = sorted(set(data.inputs) - set(model.features))
                raise InvalidRecommendationError(
                    f"Las entradas no son las features de {model.version}:"
                    f" faltan {missing}, sobran {extra}"
                )
        recommendation = Recommendation(
            **data.model_dump(exclude={"probability"}),
            probability=None if data.probability is None else _probability(data.probability),
            created_at=as_utc(now),
        )
        self.repository.add(recommendation)
        self.repository.save()
        return _recommendation_read(recommendation, model)

    def latest_recommendation(self, node_id: uuid.UUID) -> RecommendationRead | None:
        recommendation = self.repository.latest_recommendation(node_id)
        if recommendation is None:
            return None
        return _recommendation_read(recommendation, self._model_of(recommendation))

    def recommendations_after(
        self, node_id: uuid.UUID, after: datetime
    ) -> list[RecommendationRead]:
        """Las recomendaciones del nodo después de `after`, de la más vieja a la más nueva."""
        rows = self.repository.recommendations_after(node_id, as_utc(after))
        return [_recommendation_read(row, self._model_of(row)) for row in rows]

    def latest_quality(self, node_id: uuid.UUID) -> RecommendationQualityRead | None:
        """La revisión de calidad de la última recomendación del nodo, sin leer `inputs` ni el
        modelo (las alertas del detector la piden en cada revisión)."""
        row = self.repository.latest_quality(node_id)
        return None if row is None else _quality_read(*row)

    def qualities_after(
        self, node_id: uuid.UUID, after: datetime
    ) -> list[RecommendationQualityRead]:
        """Las revisiones de calidad del nodo después de `after`, de la más vieja a la más
        nueva."""
        rows = self.repository.qualities_after(node_id, as_utc(after))
        return [_quality_read(*row) for row in rows]

    def latest_recommendations(self, node_ids: Sequence[uuid.UUID]) -> list[RecommendationRead]:
        """La última recomendación de cada nodo; un nodo que nunca se analizó no aparece."""
        latest = (self.latest_recommendation(node_id) for node_id in node_ids)
        return [recommendation for recommendation in latest if recommendation is not None]

    def recommendations(
        self, node_ids: Sequence[uuid.UUID], limit: int
    ) -> list[RecommendationRead]:
        """Las `limit` recomendaciones más recientes de esos nodos, de la más nueva a la más
        vieja (`GET /analysis/runs`)."""
        rows = self.repository.list_recommendations(node_ids, limit) if node_ids else []
        return [_recommendation_read(r, self._model_of(r)) for r in rows]

    def water_rows(
        self, node_ids: Sequence[uuid.UUID], issued_from: datetime
    ) -> list[tuple[datetime, float]]:
        """`(emitida en UTC, litros)` de las órdenes de esos nodos emitidas desde
        `issued_from` que ya tienen litros. Las usa el dominio water para el agua de cada
        bomba."""
        if not node_ids:
            return []
        rows = self.repository.water_rows(node_ids, as_utc(issued_from))
        return [(as_utc(issued_at), float(liters)) for issued_at, liters in rows]

    def node_settings(self, node_id: uuid.UUID) -> NodeSettingsRead:
        """Ajustes del nodo; los de fábrica si nunca se ajustaron (no se guardan)."""
        settings = self.repository.node_settings(node_id)
        if settings is None:
            return NodeSettingsRead(
                node_id=node_id,
                automatic_mode=DEFAULT_AUTOMATIC_MODE,
                max_duration_s=DEFAULT_MAX_DURATION_S,
                soil_moisture_trigger_pct=DEFAULT_SOIL_MOISTURE_TRIGGER_PCT,
                read_interval_s=DEFAULT_READ_INTERVAL_S,
                nominal_flow_lpm=None,
                updated_by=None,
                updated_at=None,
            )
        return NodeSettingsRead(
            node_id=settings.node_id,
            automatic_mode=settings.automatic_mode,
            max_duration_s=settings.max_duration_s,
            soil_moisture_trigger_pct=as_float(settings.soil_moisture_trigger_pct),
            read_interval_s=settings.read_interval_s,
            nominal_flow_lpm=as_float(settings.nominal_flow_lpm),
            updated_by=settings.updated_by,
            updated_at=as_utc(settings.updated_at),
        )

    def update_node_settings(
        self, node_id: uuid.UUID, data: NodeSettingsUpdate, updated_by: uuid.UUID
    ) -> NodeSettingsRead:
        """Cambia solo los ajustes enviados y deja quién los cambió.

        La primera vez crea la fila: lo que no se envía queda con los valores de fábrica.
        Quién puede cambiar cada ajuste lo decide la API (`FARMER_SETTINGS`). Lanza
        `NodeNotFoundError` si el nodo no existe.
        """
        self.devices.get_node(node_id)
        settings = self.repository.node_settings(node_id)
        if settings is None:
            settings = IrrigationNodeSettings(node_id=node_id)
            self.repository.add(settings)
        for name, value in data.changes().items():
            # Las columnas NUMERIC reciben Decimal por texto, sin el error binario del float.
            setattr(settings, name, Decimal(str(value)) if isinstance(value, float) else value)
        settings.updated_by = updated_by
        self.repository.save()
        return self.node_settings(node_id)

    def create_command(self, data: CommandCreate, now: datetime) -> CommandRead:
        """Registra una orden `pending` para que el ingestor la envíe.

        Además de lo que valida `CommandCreate`, un `start` no pasa del `max_duration_s` del
        nodo, y uno automático solo sale de una recomendación del mismo nodo que consultó el
        modelo y recomendó regar: si la inferencia no respondió, no se riega solo (tarjeta 14).
        """
        if data.action == "start":
            limit_s = self.node_settings(data.node_id).max_duration_s
            if data.duration_s > limit_s:
                raise InvalidCommandError(
                    f"duration_s={data.duration_s} supera el máximo del nodo ({limit_s} s)"
                )
        if data.recommendation_id is not None or (
            data.origin == "automatic" and data.action == "start"
        ):
            self._check_recommendation(data)
        command = IrrigationCommand(**data.model_dump(), issued_at=as_utc(now))
        self.repository.add(command)
        self.repository.save()
        return commands.command_read(command, [])

    def request_command(self, data: CommandCreate, now: datetime) -> CommandRead:
        """Registra la orden si el nodo puede cumplirla ya (`POST .../commands`).

        Lanza `CommandConflictError` si el nodo está desconectado (la orden no le llegaría y
        regaría tarde, RF-16) o si se pide `start` mientras ya riega: encadenar riegos pasaría
        el máximo del nodo. Un `stop` siempre se acepta con el nodo en línea, porque apagar es
        lo seguro. Las salvaguardas de `create_command` siguen aplicando.
        """
        status = self.devices.get_status(data.node_id)
        if status is None or not status.online:
            raise CommandConflictError("El nodo está desconectado: la orden no le llegaría")
        if data.action == "start" and (
            status.valve_open or self.active_command(data.node_id, now) is not None
        ):
            raise CommandConflictError("El nodo ya está regando: apáguelo antes de otro riego")
        return self.create_command(data, now)

    def active_command(self, node_id: uuid.UUID, now: datetime) -> CommandRead | None:
        """El riego en curso o por empezar del nodo, o `None`.

        Es un `start` sin cerrar que el nodo no rechazó ni completó y cuya duración no se ha
        cumplido: desde el primer `accepted` o, si sigue `pending`, desde que se emitió. Pasada
        la duración no cuenta aunque falte el ack, porque el nodo corta el relé solo.
        """
        running = self._running(node_id, now)
        return None if running is None else commands.command_read(*running)

    def irrigation_status(self, node_id: uuid.UUID, now: datetime) -> NodeIrrigationStatus:
        """Válvula, riego en curso, modo automático y agua de hoy del nodo.

        La válvula es la que reporta el nodo; si no la reporta (firmware sin `valve_open`),
        se toma abierta mientras haya un riego aceptado en curso. Los litros se estiman con el
        caudal nominal del nodo mientras no haya caudalímetro (`datos-api.md`, «Agua
        aplicada»). La lluvia es la del pronóstico vigente a la hora de decisión, con la regla
        del veto (`recommendation.rain_blocks`).
        """
        settings = self.node_settings(node_id)
        node = self.devices.get_node(node_id)
        decision = inputs.decision_hour(now)
        forecast = self.weather.forecast_at(node.farm_id, decision, decision, FORECAST_HOURS)
        rain = None if forecast is None else forecast.precipitation_probability_pct
        status = self.devices.get_status(node_id)
        running = self._running(node_id, now)
        active = None
        if running is not None:
            command, events = running
            state, _ = commands.ack_state(events)
            active = ActiveCommand(
                command_id=command.command_id,
                origin=command.origin,
                issued_at=as_utc(command.issued_at),
                duration_s=command.duration_s,
                ends_at=commands.ends_at(command, events),
                status=state,
                water_volume_l=commands.liters_so_far(
                    command, events, now, settings.nominal_flow_lpm
                ),
            )
        reported = None if status is None else status.valve_open
        closed_today = self.repository.water_since(node_id, commands.farm_day_start(now))
        in_course = 0.0 if active is None else active.water_volume_l or 0.0
        return NodeIrrigationStatus(
            node_id=node_id,
            online=status is not None and status.online,
            valve_open=reported
            if reported is not None
            else active is not None and active.status == "accepted",
            automatic_mode=settings.automatic_mode,
            max_duration_s=settings.max_duration_s,
            active_command=active,
            water_today_l=round(float(closed_today) + in_course, 3),
            rain_probability_pct=rain,
            rain_blocks_irrigation=recommendation.rain_blocks(rain),
        )

    def command_totals(
        self, node_ids: Sequence[uuid.UUID], start: datetime, end: datetime
    ) -> CommandTotals:
        """Riegos de esos nodos pedidos entre `start` y `end` (los dos incluidos)."""
        if not node_ids:
            return CommandTotals(count=0, completed=0, water_l=0.0)
        count, completed, water_l = self.repository.start_totals(
            node_ids, as_utc(start), as_utc(end)
        )
        return CommandTotals(count=count, completed=completed, water_l=float(water_l or 0))

    def analysis_totals(
        self, node_ids: Sequence[uuid.UUID], start: datetime, end: datetime
    ) -> AnalysisTotals:
        """Análisis de esos nodos guardados entre `start` y `end` (los dos incluidos)."""
        if not node_ids:
            return AnalysisTotals(runs=0, recommended=0)
        runs, recommended = self.repository.recommendation_totals(
            node_ids, as_utc(start), as_utc(end)
        )
        return AnalysisTotals(runs=runs, recommended=recommended)

    def command_history(self, node_ids: Sequence[uuid.UUID], limit: int) -> list[CommandRead]:
        """Las `limit` órdenes más recientes de esos nodos con su estado
        (`GET /irrigation/commands`)."""
        rows = self.repository.list_commands(node_ids, limit) if node_ids else []
        events = self.repository.events_of([c.command_id for c in rows])
        return [commands.command_read(c, events[c.command_id]) for c in rows]

    def claim_commands_to_send(self, now: datetime) -> list[CommandRead]:
        """Toma las órdenes por enviar y las marca enviadas (`sent_at`) antes de publicarlas.

        Solo las que no pasaron `ORDER_TIMEOUT` desde que se emitieron: una vieja ya no se
        envía y `expire_unanswered` la cierra. Marcar antes de publicar evita que dos copias
        del ingestor envíen la misma (bloqueo de fila); si la publicación falla, la orden
        vence en vez de reenviarse sin control.
        """
        moment = as_utc(now)
        claimed = self.repository.claim_unsent(moment - ORDER_TIMEOUT)
        for command in claimed:
            command.sent_at = moment
        self.repository.save()
        return [commands.command_read(command, []) for command in claimed]

    def expire_unanswered(self, now: datetime) -> list[CommandRead]:
        """Cierra con `expired` los `start` sin ningún ack pasado `ORDER_TIMEOUT`.

        Un `stop` no tiene motivo de fin (CHECK de la tabla): si no llega su ack, sigue
        `pending` y el riego termina igual al cumplir su duración en el nodo.
        """
        moment = as_utc(now)
        overdue = self.repository.unanswered_starts(moment - ORDER_TIMEOUT)
        for command in overdue:
            commands.close(command, [], moment, "expired", None)
        self.repository.save()
        return [commands.command_read(command, []) for command in overdue]

    def closed_since(self, since: datetime, end_reasons: Collection[str]) -> list[CommandRead]:
        """Órdenes cerradas desde `since` con alguno de esos motivos (las revisa alerts)."""
        closed = self.repository.closed_since(as_utc(since), tuple(end_reasons))
        events = self.repository.events_of([command.command_id for command in closed])
        return [commands.command_read(c, events.get(c.command_id, [])) for c in closed]

    def record_ack(self, node_id: uuid.UUID, ack: CommandAck) -> CommandRead:
        """Guarda el ack del nodo y cierra lo que termina con él.

        - `completed` o `rejected` de un `start` lo cierran con ese motivo y sus litros.
        - `completed` de un `stop` manual cierra el riego en curso con `stopped_by_user`.

        Un ack repetido (QoS 1) se guarda otra vez, pero no vuelve a cerrar nada. Un ack que
        llega tarde a una orden vencida queda en el historial y la orden sigue vencida: el
        nodo corta el relé al cumplir la duración. Lanza `UnknownCommandError` si la orden no
        existe o es de otro nodo: un nodo no puede confirmar órdenes ajenas.
        """
        command = self.repository.get_command(ack.command_id)
        if command is None or command.node_id != node_id:
            raise UnknownCommandError(f"La orden {ack.command_id} no es de este nodo")
        received_at = as_utc(ack.received_at)
        running = self._running(node_id, received_at) if command.action == "stop" else None
        self.repository.add(
            IrrigationCommandEvent(
                command_id=command.command_id,
                status=ack.status,
                detail=ack.detail,
                received_at=received_at,
            )
        )
        self.repository.flush()
        events = self.repository.events_of([command.command_id])[command.command_id]
        flow = self.node_settings(node_id).nominal_flow_lpm
        if command.action == "start" and command.finished_at is None:
            if ack.status in ("completed", "rejected"):
                commands.close(command, events, received_at, ack.status, flow)
        elif ack.status == "completed" and command.origin == "manual" and running is not None:
            start, start_events = running
            commands.close(start, start_events, received_at, "stopped_by_user", flow)
        self.repository.save()
        return commands.command_read(command, events)

    def irrigation_by_hour(
        self, node_id: uuid.UUID, start: datetime, end: datetime
    ) -> list[IrrigationHour]:
        """Cada hora UTC de `[start, end)` y si el nodo regó en ella, por la válvula o a mano
        (criterio en `history`)."""
        if not timedelta(0) < as_utc(end) - as_utc(start) <= MAX_HISTORY_RANGE:
            raise InvalidRangeError(
                f"El rango {start}..{end} debe ser positivo y de {MAX_HISTORY_RANGE.days} días"
                " o menos"
            )
        hours = history.hours_between(start, end)
        # Un riego que empezó hasta `MAX_DURATION_S` antes de la primera hora puede llegar a ella.
        starts = self.repository.accepted_starts(
            node_id,
            hours[0] - timedelta(seconds=MAX_DURATION_S),
            hours[-1] + history.HOUR,
        )
        hand = self.repository.hand_watering_spans(
            node_id,
            hours[0] - timedelta(minutes=HAND_WATERING_MAX_DURATION_MIN),
            hours[-1] + history.HOUR,
        )
        intervals = [history.watering_interval(s) for s in starts]
        intervals += [history.hand_watering_interval(w) for w in hand]
        seconds = history.seconds_by_hour(hours, intervals)
        # Un riego a mano sin duración no suma segundos, pero su hora sí va regada.
        hand_hours = {history.floor_hour(w.watered_at) for w in hand}
        return [
            IrrigationHour(hour=hour, irrigated=total > 0 or hour in hand_hours, irrigated_s=total)
            for hour, total in zip(hours, seconds, strict=True)
        ]

    def record_hand_watering(self, data: HandWateringCreate, now: datetime) -> HandWateringRead:
        """Guarda un riego hecho a mano cerca del nodo. Quien llama ya revisó que la persona ve
        la finca y que el nodo es de ella; la FK compuesta lo vuelve a exigir.

        Lanza `InvalidHandWateringError` si `watered_at` es posterior a `now` o de hace más de
        `HAND_WATERING_MAX_AGE`. Una hora sin zona se toma como UTC.
        """
        watered_at = as_utc(data.watered_at)
        if watered_at > as_utc(now):
            raise InvalidHandWateringError("La fecha del riego no puede ser futura")
        if as_utc(now) - watered_at > HAND_WATERING_MAX_AGE:
            raise InvalidHandWateringError(
                f"Solo se anotan riegos de los últimos {HAND_WATERING_MAX_AGE.days} días"
            )
        watering = HandWatering(**data.model_dump(exclude={"watered_at"}), watered_at=watered_at)
        self.repository.add(watering)
        self.repository.save()
        return HandWateringRead.model_validate(watering)

    def hand_waterings(
        self,
        farm_ids: Sequence[uuid.UUID],
        limit: int,
        node_id: uuid.UUID | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[HandWateringRead]:
        """Riegos a mano de esas fincas (y de ese nodo, si se da) con `watered_at` entre
        `start` y `end` (los dos incluidos y opcionales), del más reciente al más viejo.
        Quien llama decide qué fincas ve la persona. Lanza `InvalidRangeError` si el rango
        está invertido."""
        if start is not None and end is not None and as_utc(start) > as_utc(end):
            raise InvalidRangeError(f"El rango {start}..{end} está invertido")
        if not farm_ids:
            return []
        rows = self.repository.list_hand_waterings(
            farm_ids,
            node_id,
            None if start is None else as_utc(start),
            None if end is None else as_utc(end),
            limit,
        )
        return [HandWateringRead.model_validate(row) for row in rows]

    def delete_hand_watering(
        self,
        watering_id: int,
        farm_ids: Collection[uuid.UUID],
        user_id: uuid.UUID,
        may_delete_any: bool,
    ) -> None:
        """Borra un riego a mano. Lo borra quien lo anotó o, si `may_delete_any`, cualquiera
        que vea la finca (un `admin`).

        Lanza `HandWateringNotFoundError` si no existe o su finca no está en `farm_ids` (así
        la API no revela lo ajeno) y `HandWateringForbiddenError` si es de otra persona.
        """
        watering = self.repository.get_hand_watering(watering_id)
        if watering is None or watering.farm_id not in farm_ids:
            raise HandWateringNotFoundError(f"No existe el riego a mano {watering_id}")
        if watering.recorded_by != user_id and not may_delete_any:
            raise HandWateringForbiddenError("Solo quien anotó el riego o un admin lo borra")
        self.repository.delete(watering)
        self.repository.save()

    def dataset(
        self, node_id: uuid.UUID, first_hour: datetime, last_hour: datetime
    ) -> list[dataset.DatasetRow]:
        """Dataset horario del nodo de `first_hour` a `last_hour` (horas en punto UTC, las dos
        incluidas) para exportar (RF-22). Qué lleva cada fila está en `dataset`.

        Lanza `NodeNotFoundError` si el nodo no existe e `InvalidRangeError` si las horas no son
        en punto, están invertidas o abarcan más de 31 días.
        """
        first, last = as_utc(first_hour), as_utc(last_hour)
        if first != history.floor_hour(first) or last != history.floor_hour(last):
            raise InvalidRangeError(f"Las horas {first}..{last} deben ser en punto")
        # La última hora cuenta el riego hasta `last + 1 h`: el rango cabe en `MAX_HISTORY_RANGE`.
        if not timedelta(0) <= last - first <= MAX_HISTORY_RANGE - history.HOUR:
            raise InvalidRangeError(
                f"El rango {first}..{last} debe ir hacia adelante y abarcar"
                f" {MAX_HISTORY_RANGE.days} días o menos"
            )
        node = self.devices.get_node(node_id)
        readings = self.telemetry.hourly_readings(node.id, first, last)
        observations = self.weather.observed_hours(node.farm_id, first, last)
        forecasts = self.weather.forecasts_by_hour(node.farm_id, first, last, FORECAST_HOURS)
        irrigation = self.irrigation_by_hour(node.id, first, last + history.HOUR)
        return dataset.build_rows(readings, observations, forecasts, irrigation)

    def hourly_inputs(self, node_id: uuid.UUID, now: datetime) -> inputs.NodeInputs:
        """Serie de 721 horas del nodo hasta la hora de decisión, lista para la inferencia.

        Qué lleva cada fila está en `inputs`. Lanza `NodeNotFoundError` si el nodo no existe.
        """
        node = self.devices.get_node(node_id)
        decision = inputs.decision_hour(now)
        first = decision - inputs.HISTORY_HOURS * history.HOUR
        readings = self.telemetry.hourly_readings(node.id, first, decision)
        observations = self.weather.observed_hours(node.farm_id, first, decision)
        forecast = self.weather.forecast_at(node.farm_id, decision, decision, FORECAST_HOURS)
        irrigation = self.irrigation_by_hour(node.id, first, decision + history.HOUR)
        return inputs.NodeInputs(
            node_id=node.id,
            decision_hour=decision,
            variety=inputs.variety_key(self.devices.node_variety(node.id)),
            hours=inputs.build_hours(decision, readings, observations, forecast, irrigation),
            readings_last_hour=readings[-1].readings,
            forecast_issued_at=None if forecast is None else forecast.issued_at,
        )

    def recommend(self, node_id: uuid.UUID, now: datetime, trigger: Trigger) -> RecommendationRead:
        """Pide al modelo vigente la recomendación del nodo, aplica las reglas duras y la guarda.

        Siempre guarda una: sin modelo vigente o sin inferencia (caída, 503, timeout), con
        `model_id` vacío, sin regar y con el motivo (tarjeta 14). Las reglas y el texto de
        `reason` están en `recommendation`. Lanza `NodeNotFoundError` si el nodo no existe.

        No crea órdenes de riego: el riego automático lo decide `irrigate_if_due`, que llama la
        corrida programada (`recommend_active_nodes`).
        """
        series = self.hourly_inputs(node_id, now)
        model = self.active_model()
        prediction, error = None, None
        if model is not None:
            payload = {
                "variety": series.variety,
                "hours": [row.model_dump(mode="json") for row in series.hours],
            }
            try:
                prediction = self.predict(payload)
            except InferenceError as failure:
                logger.warning("Sin inferencia para el nodo %s: %s", node_id, failure)
                error = str(failure)
        data = recommendation.decide(series, trigger, model, prediction, error)
        checked = quality.reading_quality(series, self.check_quality, node_id)
        return self.record_recommendation(data.model_copy(update={"quality": checked}), now)

    def recommend_nodes(
        self, nodes: Sequence[NodeRead], now: datetime, trigger: Trigger
    ) -> RecommendationBatch:
        """Recomienda para cada nodo. Si uno falla, se registra en el log y se sigue."""
        done: list[RecommendationRead] = []
        failed: list[uuid.UUID] = []
        for node in nodes:
            try:
                done.append(self.recommend(node.id, now, trigger))
            except Exception:
                # Un nodo con datos rotos o una caída de la base no debe dejar sin
                # recomendación a los demás; se descarta lo que quedó a medias.
                self.session.rollback()
                logger.exception("No se pudo recomendar para el nodo %s", node.mqtt_node_id)
                failed.append(node.id)
        return RecommendationBatch(recommendations=done, failed=failed)

    def recommend_active_nodes(self, now: datetime) -> RecommendationBatch:
        """La corrida programada (`avonitor-recommend`): todos los nodos activos, y riega solos
        los que están en modo automático y lo necesitan (`irrigate_if_due`).

        Antes ajusta la calibración de la sonda de cada nodo (ADR 0015), para que la
        recomendación ya use el porcentaje corregido.
        """
        nodes = self.devices.active_nodes()
        for node in nodes:
            try:
                self.telemetry.calibration.auto_calibrate(node.id, now)
            except Exception:
                # Sin ajuste se recomienda con la calibración que había; no frena a los demás.
                self.session.rollback()
                logger.exception("No se pudo ajustar la sonda del nodo %s", node.mqtt_node_id)
        batch = self.recommend_nodes(nodes, now, "automatic")
        for done in batch.recommendations:
            command = self.irrigate_if_due(done, now)
            if command is not None:
                batch.commands.append(command)
        return batch

    def scheduled_run_done(self, since: datetime) -> bool:
        """True si otra copia ya corrió el análisis programado desde `since` (el inicio de la
        franja, `avonitor_core.scheduling`): esta copia no lo repite."""
        return self.repository.automatic_since(since)

    def irrigate_if_due(self, done: RecommendationRead, now: datetime) -> CommandRead | None:
        """Crea la orden automática de esa recomendación si corresponde (`automatic.py`).

        Si el nodo se desconectó o ya está regando (`request_command`), no se riega y queda
        en el log: el siguiente análisis lo vuelve a intentar.
        """
        readings = self.telemetry.latest_readings(done.node_id, limit=1)
        last_reading_at = readings[0].received_at if readings else None
        settings = self.node_settings(done.node_id)
        duration_s, why = automatic.automatic_duration(done, settings, last_reading_at, now)
        if duration_s is None:
            logger.info("Sin riego automático en el nodo %s: %s", done.node_id, why)
            return None
        data = CommandCreate(
            node_id=done.node_id,
            action="start",
            duration_s=duration_s,
            origin="automatic",
            recommendation_id=done.id,
        )
        try:
            command = self.request_command(data, now)
        except (CommandConflictError, InvalidCommandError) as refused:
            logger.warning("Riego automático no enviado al nodo %s: %s", done.node_id, refused)
            return None
        logger.info("Riego automático de %d s en el nodo %s: %s", duration_s, done.node_id, why)
        return command

    def _running(
        self, node_id: uuid.UUID, now: datetime
    ) -> tuple[IrrigationCommand, list[IrrigationCommandEvent]] | None:
        """El `start` en curso del nodo con sus acks (criterio en `commands.is_running`)."""
        moment = as_utc(now)
        starts = self.repository.unfinished_starts(
            node_id, moment - timedelta(seconds=MAX_DURATION_S)
        )
        events = self.repository.events_of([c.command_id for c in starts])
        for command in starts:
            if commands.is_running(command, events[command.command_id], moment):
                return command, events[command.command_id]
        return None

    def _model_of(self, recommendation: Recommendation) -> AiModel | None:
        if recommendation.model_id is None:
            return None
        return self.repository.get_model(recommendation.model_id)

    def _activate(self, model: AiModel) -> AiModelRead:
        # Primero se apaga el anterior: el índice único parcial no admite dos activos ni un
        # instante, y las dos sentencias van en la misma transacción.
        self.repository.deactivate_models(model.name, keep=model.id)
        model.is_active = True
        self.repository.save()
        return AiModelRead.model_validate(model)

    def _check_recommendation(self, data: CommandCreate) -> None:
        if data.recommendation_id is None:
            raise InvalidCommandError("Un riego automático necesita su recomendación")
        recommendation = self.repository.get_recommendation(data.recommendation_id)
        if recommendation is None or recommendation.node_id != data.node_id:
            raise InvalidCommandError(
                f"La recomendación {data.recommendation_id} no es de este nodo"
            )
        automatic_start = data.origin == "automatic" and data.action == "start"
        if automatic_start and (
            recommendation.model_id is None or not recommendation.irrigation_recommended
        ):
            raise InvalidCommandError(
                "La recomendación no pide regar o no consultó el modelo: no se riega solo"
            )


def _probability(value: float) -> Decimal:
    # Por texto y a cuatro decimales, como la columna NUMERIC(5,4).
    return Decimal(str(round(value, 4)))


def _quality_read(created_at: datetime, quality: dict | None) -> RecommendationQualityRead:
    return RecommendationQualityRead(created_at=as_utc(created_at), quality=quality)


def _recommendation_read(
    recommendation: Recommendation, model: AiModel | None
) -> RecommendationRead:
    return RecommendationRead(
        id=recommendation.id,
        node_id=recommendation.node_id,
        model_id=recommendation.model_id,
        model_version=None if model is None else model.version,
        irrigation_recommended=recommendation.irrigation_recommended,
        probability=as_float(recommendation.probability),
        inputs=recommendation.inputs,
        trigger=recommendation.trigger,
        reason=recommendation.reason,
        quality=recommendation.quality,
        created_at=as_utc(recommendation.created_at),
    )
