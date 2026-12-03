"""Estado de un nodo simulado y los mensajes que publica (`contracts/schemas/`).

No usa MQTT: arma los mensajes para que se puedan probar sin broker. Los valores son de
ejemplo, para que las gráficas y las reglas tengan algo que mostrar, no climatología.
"""

import math
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta

# Calibración del YL-100 medida con el firmware v1.5 (`modelo-datos.md`, telemetry_readings).
ADC_DRY = 4095
ADC_WET = 1639
# Colombia está en UTC-5 todo el año: la luz y la temperatura siguen la hora local.
LOCAL_UTC_OFFSET = timedelta(hours=-5)
DAYLIGHT_HOURS = range(6, 18)
# El suelo se seca de a poco entre lecturas y no baja de aquí.
SOIL_DRYING_PCT_PER_READING = 0.05
SOIL_FLOOR_PCT = 20.0
# Con la válvula abierta el suelo se moja (valor de ejemplo para ver subir la humedad).
SOIL_WETTING_PCT_PER_MIN = 2.0
SOIL_CEILING_PCT = 95.0
# Lo que admite `irrigation-command.v1`, igual que el relé del firmware (`relay_guard`).
MAX_DURATION_S = 3600
COMMAND_SCHEMA = "irrigation-command.v1"
# Curva diaria de ejemplo: mínima cerca de las 5 h y máxima cerca de las 14 h locales.
TEMP_MEAN_C = 21.0
TEMP_AMPLITUDE_C = 5.0
TEMP_PEAK_HOUR = 14
HUMIDITY_MEAN_PCT = 75.0
HUMIDITY_AMPLITUDE_PCT = 12.0
NOISE = {"soil": 0.3, "temp": 0.15, "humidity": 0.6, "rssi": 3}
# Diferencia de ejemplo entre los dos sensores de humedad del suelo de un nodo.
SOIL_SENSOR_OFFSET_PCT = 0.6
BASE_RSSI_DBM = -67
FIRMWARE_VERSION = "simulador-0.1.0"


def clamp(value: float, low: float, high: float) -> float:
    return min(high, max(low, value))


def soil_adc_from_pct(soil_pct: float) -> int:
    """ADC crudo que daría el YL-100 para ese porcentaje: más agua, menos ADC."""
    return round(ADC_DRY - soil_pct / 100 * (ADC_DRY - ADC_WET))


def iso_utc(moment: datetime) -> str:
    return moment.isoformat().replace("+00:00", "Z")


@dataclass
class SimulatedNode:
    """Un nodo con su humedad de suelo y su contador `seq`."""

    node_id: str
    rng: random.Random
    soil_moisture_pct: float = 45.0
    seq: int = 0
    started_at: datetime | None = None
    lost: list[int] = field(default_factory=list)
    # Riego en curso: la orden `start` y cuándo corta el relé.
    irrigation_command_id: str | None = None
    irrigation_duration_s: int | None = None
    irrigation_ends_at: datetime | None = None
    watered_until: datetime | None = None

    @property
    def valve_open(self) -> bool:
        return self.irrigation_command_id is not None

    def handle_command(self, message: dict, now: datetime) -> list[dict]:
        """Acks que respondería el nodo a una orden, con las salvaguardas del firmware.

        Un `start` mientras riega se rechaza (`busy`): encadenar órdenes pasaría el tope. Una
        orden mal formada se ignora.
        """
        command_id, action = message.get("command_id"), message.get("action")
        if message.get("schema") != COMMAND_SCHEMA or not isinstance(command_id, str):
            return []
        if action == "stop":
            if self.valve_open:
                self.water_until(now)
                self.irrigation_command_id = self.irrigation_ends_at = None
            return [command_ack(command_id, "stop", "completed")]
        duration_s = message.get("duration_s")
        valid_duration = isinstance(duration_s, int) and 1 <= duration_s <= MAX_DURATION_S
        if action != "start" or not valid_duration:
            # Sin acción o duración válidas no hay ack que cumpla el contrato (un `start` lleva
            # `duration_s` de 1 a 3600): se ignora y la orden vence en el core.
            return []
        if self.valve_open:
            return [command_ack(command_id, action, "rejected", "busy", duration_s)]
        self.irrigation_command_id, self.irrigation_duration_s = command_id, duration_s
        self.irrigation_ends_at = now + timedelta(seconds=duration_s)
        self.watered_until = now
        return [command_ack(command_id, action, "accepted", duration_s=duration_s)]

    def check_valve(self, now: datetime) -> list[dict]:
        """Corta el relé al cumplir la duración y devuelve el `completed` de esa orden."""
        if not self.valve_open or now < self.irrigation_ends_at:
            return []
        command_id, duration_s = self.irrigation_command_id, self.irrigation_duration_s
        self.water_until(self.irrigation_ends_at)
        self.irrigation_command_id = self.irrigation_ends_at = None
        return [command_ack(command_id, "start", "completed", duration_s=duration_s)]

    def water_until(self, moment: datetime) -> None:
        """Suma a la humedad del suelo lo regado desde la última vez."""
        if self.watered_until is None or moment <= self.watered_until:
            return
        minutes = (moment - self.watered_until).total_seconds() / 60
        self.soil_moisture_pct = min(
            SOIL_CEILING_PCT, self.soil_moisture_pct + minutes * SOIL_WETTING_PCT_PER_MIN
        )
        self.watered_until = moment

    def next_reading(self, now: datetime, loss_pct: float = 0.0) -> dict | None:
        """Mensaje `telemetry.v2` de esta lectura, o `None` si se «pierde».

        Un mensaje perdido igual consume su `seq`, como en el nodo real: así el sistema
        ve el hueco y puede medir la pérdida.
        """
        self.started_at = self.started_at or now
        seq = self.seq
        self.seq += 1
        if self.valve_open:
            self.water_until(now)
        self.soil_moisture_pct = max(
            SOIL_FLOOR_PCT, self.soil_moisture_pct - SOIL_DRYING_PCT_PER_READING
        )
        if self.rng.random() * 100 < loss_pct:
            self.lost.append(seq)
            return None
        local_hour = (now + LOCAL_UTC_OFFSET).hour + (now.minute / 60)
        phase = math.cos((local_hour - TEMP_PEAK_HOUR) / 24 * 2 * math.pi)
        # Redondeado antes de calcular el ADC: así los dos valores del mensaje coinciden.
        soil = round(clamp(self.soil_moisture_pct + self.noise("soil"), 0, 100), 1)
        return {
            "schema": "telemetry.v2",
            "node_id": self.node_id,
            "ts": iso_utc(now),
            "seq": seq,
            "readings": {
                "soil_moisture_pct": soil,
                "soil_adc_raw": soil_adc_from_pct(soil),
                "air_temperature_c": round(
                    clamp(TEMP_MEAN_C + TEMP_AMPLITUDE_C * phase + self.noise("temp"), -20, 60), 1
                ),
                "air_humidity_pct": round(
                    clamp(
                        HUMIDITY_MEAN_PCT - HUMIDITY_AMPLITUDE_PCT * phase + self.noise("humidity"),
                        0,
                        100,
                    ),
                    1,
                ),
                "light_detected": int(local_hour) in DAYLIGHT_HOURS,
            },
            "sensors": {
                "soil_moisture_1_pct": round(clamp(soil - SOIL_SENSOR_OFFSET_PCT, 0, 100), 1),
                "soil_moisture_2_pct": round(clamp(soil + SOIL_SENSOR_OFFSET_PCT, 0, 100), 1),
            },
            "rssi_dbm": round(BASE_RSSI_DBM + self.noise("rssi")),
        }

    def status(self, now: datetime, online: bool = True) -> dict:
        """Mensaje `node-status.v1`. Desconectado es lo mismo que publica el Last Will."""
        if not online:
            return {"schema": "node-status.v1", "online": False}
        uptime_s = int((now - (self.started_at or now)).total_seconds())
        return {
            "schema": "node-status.v1",
            "online": True,
            "firmware_version": FIRMWARE_VERSION,
            "uptime_s": uptime_s,
            "valve_open": self.valve_open,
            "ts": iso_utc(now),
        }

    def noise(self, kind: str) -> float:
        amplitude = NOISE[kind]
        return self.rng.uniform(-amplitude, amplitude)


def command_ack(
    command_id: str,
    action: str | None,
    status: str,
    detail: str | None = None,
    duration_s: int | None = None,
) -> dict:
    """Ack `irrigation-command.v1` con lo que pide el contrato (sin campos vacíos)."""
    ack = {"schema": COMMAND_SCHEMA, "command_id": command_id, "action": action, "status": status}
    if duration_s is not None:
        # El contrato exige `duration_s` en todo mensaje `start`, también en el ack.
        ack["duration_s"] = duration_s
    if detail is not None:
        ack["detail"] = detail
    return ack
