/**
 * Motor "en vivo" del simulador (`VITE_USE_MOCKS=true`). Mientras la página está abierta,
 * los nodos en línea publican lecturas como lo harían por MQTT (`telemetry.v2`, con `seq`),
 * de vez en cuando se pierde un mensaje, el riego humedece el suelo, el modelo se ejecuta
 * según su programación y el nodo desconectado vuelve. No es la lógica real: el core decide;
 * aquí solo se imita lo justo para que la maqueta se sienta como el sistema funcionando.
 */
import { dailyTarget, isDaylight } from './mockData';
import { addAlert, nodeName } from './mockEvents';
import { startIrrigation } from './mockIrrigation';
import { buildAnalysisRun } from './mockSeeds';

/**
 * El firmware lee cada 60 s (`READ_INTERVAL_S` de config_example.py); el simulador publica
 * 12 veces más rápido para que la demostración se mueva a la vista.
 */
export const LIVE_INTERVAL_S = 5;
const LIVE_INTERVAL_MS = LIVE_INTERVAL_S * 1000;
const MINUTE_MS = 60_000;
const HOUR_MS = 60 * MINUTE_MS;
/** Se guarda una hora de lecturas por nodo: lo que mide el monitoreo de pérdida de datos. */
const RECENT_MAX = HOUR_MS / LIVE_INTERVAL_MS;
export const EXPECTED_READINGS_PER_HOUR = RECENT_MAX;
/** Probabilidad de que un mensaje no llegue; el FDC acepta hasta 5 % de pérdida. */
const PACKET_LOSS_PROBABILITY = 0.02;
/** El nodo desconectado vuelve a los 90 s de abrir la página, para ver el cambio en vivo. */
const RECONNECT_AFTER_MS = 90_000;
/** Ritmos de ejemplo de la humedad del suelo, en puntos de % por minuto. */
const SOIL_DRYING_PCT_PER_MIN = 0.02;
const SOIL_WETTING_PCT_PER_MIN = 1.5;
const SOIL_SATURATED_PCT = 85;
/** Diferencia de ejemplo entre los dos sensores capacitivos de un nodo. */
const SOIL_SENSOR_OFFSET_PCT = 0.6;
/** Fracción de la distancia al patrón diario que recorre el aire en cada lectura. */
const PULL_TO_PATTERN = 0.04;
/** Ruido de medición (amplitud) de cada sensor. */
const NOISE = { soil: 0.3, temp: 0.15, humidity: 0.6 };
/** Las nubes tapan entre 0 % y 45 % de la luz y cambian poco a poco. */
const CLOUD_MIN = 0.55;
const CLOUD_STEP = 0.03;
/**
 * Con nubes más densas que esto el LDR no alcanza el umbral de su potenciómetro y marca
 * oscuro aunque sea de día (valor de ejemplo).
 */
const LDR_DARK_BELOW_CLOUD = 0.62;
const RSSI_JITTER_DBM = 3;
/** Riego automático de ejemplo, igual al que ya está en el historial (10 min). */
const AUTO_IRRIGATION_S = 600;
/** Umbral de ejemplo de la alerta de suelo seco; el real lo define el core. */
const SOIL_LOW_ALERT_PCT = 25;

const jitter = (amplitude) => (Math.random() * 2 - 1) * amplitude;
const round1 = (value) => Math.round(value * 10) / 10;
const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

/**
 * Estado en vivo de cada nodo con una hora de lecturas previas, para que las gráficas
 * tengan historia desde el primer momento. Los nodos desconectados la tienen hasta que se
 * cayeron.
 *
 * @param {object} state Estado del simulador con `devices` e `irrigationSettings`.
 * @param {Date} now
 */
export function createLiveState(state, now) {
  const live = { startedAt: now.getTime(), lastTickAt: now.getTime(), nodes: {} };
  state.live = live;
  state.devices.forEach((device, index) => {
    const seed = device.latest_reading;
    // Un nodo en línea trae lecturas hasta ahora; uno caído, hasta que se desconectó.
    const endMs = device.online ? now.getTime() : Date.parse(device.last_seen_at);
    const startMs = endMs - HOUR_MS;
    live.nodes[device.node_id] = {
      seq: 1000 * (index + 1),
      // La lectura guardada es el punto de llegada: se arranca una hora antes, más húmedo.
      soil: seed.soil_moisture_pct + SOIL_DRYING_PCT_PER_MIN * 60,
      temp: dailyTarget('air_temperature_c', new Date(startMs)),
      humidity: dailyTarget('air_humidity_pct', new Date(startMs)),
      cloud: 1,
      rssiBase: device.rssi_dbm,
      // Un sensor que en la semilla no tiene dato sigue sin darlo (p. ej. LDR suelto).
      missing: Object.keys(seed).filter((key) => seed[key] === null),
      readings: [],
    };
    for (let ts = startMs + LIVE_INTERVAL_MS; ts <= endMs; ts += LIVE_INTERVAL_MS) {
      publish(state, device, ts, { quiet: true });
    }
    device.latest_reading.stale = !device.online;
  });
}

/**
 * Avanza el simulador hasta `now`: publica las lecturas que tocan, reconecta el nodo caído y
 * ejecuta el modelo si ya le tocaba. Se llama antes de responder cada petición.
 *
 * @param {object} state
 * @param {Date} now
 */
export function advanceLive(state, now) {
  const nowMs = now.getTime();
  const live = state.live;
  while (live.lastTickAt + LIVE_INTERVAL_MS <= nowMs) {
    live.lastTickAt += LIVE_INTERVAL_MS;
    reconnectIfDue(state, live.lastTickAt);
    for (const device of state.devices) {
      if (device.online) publish(state, device, live.lastTickAt);
    }
  }
  const nextRunMs = Date.parse(nextAnalysisAt(state));
  if (nowMs >= nextRunMs) runAnalysis(state, 'automatic', new Date(nextRunMs));
}

function isIrrigating(settings, tsMs) {
  const active = settings.active_command;
  return (
    Boolean(active) && tsMs >= Date.parse(active.issued_at) && tsMs < Date.parse(active.ends_at)
  );
}

/** Una lectura del nodo en `tsMs`. Con `quiet` no genera alertas (relleno inicial). */
function publish(state, device, tsMs, { quiet = false } = {}) {
  const node = state.live.nodes[device.node_id];
  const at = new Date(tsMs);
  const minutes = LIVE_INTERVAL_MS / MINUTE_MS;
  const irrigating = isIrrigating(state.irrigationSettings[device.node_id], tsMs);

  node.seq += 1;
  node.soil = clamp(
    node.soil + (irrigating ? SOIL_WETTING_PCT_PER_MIN : -SOIL_DRYING_PCT_PER_MIN) * minutes,
    0,
    SOIL_SATURATED_PCT,
  );
  node.temp += (dailyTarget('air_temperature_c', at) - node.temp) * PULL_TO_PATTERN;
  node.humidity += (dailyTarget('air_humidity_pct', at) - node.humidity) * PULL_TO_PATTERN;
  node.cloud = clamp(node.cloud + jitter(CLOUD_STEP), CLOUD_MIN, 1);
  // El mensaje se mandó (subió el seq) pero no llegó: queda un hueco que mide la pérdida.
  if (Math.random() < PACKET_LOSS_PROBABILITY) return;

  const soil1 = clamp(node.soil - SOIL_SENSOR_OFFSET_PCT + jitter(NOISE.soil), 0, 100);
  const soil2 = clamp(node.soil + SOIL_SENSOR_OFFSET_PCT + jitter(NOISE.soil), 0, 100);
  const values = {
    soil_moisture_pct: round1((soil1 + soil2) / 2),
    air_temperature_c: round1(node.temp + jitter(NOISE.temp)),
    air_humidity_pct: round1(clamp(node.humidity + jitter(NOISE.humidity), 0, 100)),
    light_detected: isDaylight(at) && node.cloud >= LDR_DARK_BELOW_CLOUD,
  };
  for (const key of node.missing) values[key] = null;

  const previousSoil = device.latest_reading?.soil_moisture_pct;
  const reading = {
    seq: node.seq,
    ts: at.toISOString(),
    ...values,
    sensors: { soil_moisture_1_pct: round1(soil1), soil_moisture_2_pct: round1(soil2) },
    rssi_dbm: Math.round(node.rssiBase + jitter(RSSI_JITTER_DBM)),
  };
  node.readings.push(reading);
  if (node.readings.length > RECENT_MAX) node.readings.shift();

  device.latest_reading = { ts: reading.ts, stale: false, ...values, sensors: reading.sensors };
  device.last_seen_at = reading.ts;
  device.rssi_dbm = reading.rssi_dbm;

  const crossedLow =
    previousSoil >= SOIL_LOW_ALERT_PCT && values.soil_moisture_pct < SOIL_LOW_ALERT_PCT;
  if (!quiet && crossedLow) {
    addAlert(
      state,
      {
        nodeId: device.node_id,
        severity: 'warning',
        title: 'Humedad del suelo baja',
        description: `La humedad del suelo del ${device.name} bajó de ${SOIL_LOW_ALERT_PCT} %.`,
      },
      at,
    );
  }
}

/** El nodo caído vuelve a conectarse (llega su `node-status` con `online: true`). */
function reconnectIfDue(state, tsMs) {
  if (state.live.reconnected || tsMs - state.live.startedAt < RECONNECT_AFTER_MS) return;
  state.live.reconnected = true;
  // Un nodo recién registrado (nunca visto) no vuelve: nunca estuvo conectado.
  for (const device of state.devices.filter((item) => !item.online && item.last_seen_at)) {
    device.online = true;
    addAlert(
      state,
      {
        nodeId: device.node_id,
        severity: 'info',
        title: `${device.name} volvió a conectarse`,
        description: 'El nodo envía datos otra vez. Revise si quedaron lecturas sin registrar.',
      },
      new Date(tsMs),
    );
  }
}

/**
 * Hora de la próxima ejecución programada del modelo: la última automática más el
 * intervalo de `schedule_minutes`.
 *
 * @returns {string} ISO 8601.
 */
export function nextAnalysisAt(state) {
  const lastAutomaticMs = Math.max(
    state.live.startedAt - state.model.schedule_minutes * MINUTE_MS,
    ...state.analysisRuns
      .filter((run) => run.trigger === 'automatic')
      .map((run) => Date.parse(run.created_at)),
  );
  return new Date(lastAutomaticMs + state.model.schedule_minutes * MINUTE_MS).toISOString();
}

/**
 * Ejecuta el modelo para los nodos en línea con sus lecturas actuales y el clima del día. Si
 * un nodo está en modo automático y el resultado es regar, abre su válvula
 * `AUTO_IRRIGATION_S` segundos, como haría el core.
 *
 * @param {object} state
 * @param {'automatic' | 'manual'} trigger
 * @param {Date} now
 * @returns {object[]} Las ejecuciones nuevas.
 */
export function runAnalysis(state, trigger, now) {
  const firstId = Math.max(0, ...state.analysisRuns.map((run) => run.id)) + 1;
  const runs = state.devices
    .filter((device) => device.online && device.latest_reading)
    .map((device, index) => {
      const reading = device.latest_reading;
      return buildAnalysisRun({
        id: firstId + index,
        nodeId: device.node_id,
        createdAt: now.toISOString(),
        weather: state.weather,
        trigger,
        inputs: {
          soil_moisture_pct: reading.soil_moisture_pct,
          air_temperature_c: reading.air_temperature_c,
          air_humidity_pct: reading.air_humidity_pct,
          light_detected: lightShare(state.live.nodes[device.node_id].readings),
        },
      });
    });
  state.analysisRuns.push(...runs);

  for (const run of runs) {
    const settings = state.irrigationSettings[run.node_id];
    if (run.irrigation_recommended && settings.automatic_mode && !settings.active_command) {
      startIrrigation(
        state,
        run.node_id,
        { durationS: AUTO_IRRIGATION_S, origin: 'automatic', requestedBy: null },
        now,
      );
      addAlert(
        state,
        {
          nodeId: run.node_id,
          severity: 'info',
          title: 'Riego automático iniciado',
          description: `El modelo recomendó regar el ${nodeName(state, run.node_id)}; la válvula se cerrará sola en ${AUTO_IRRIGATION_S / 60} min.`,
        },
        now,
      );
    }
  }
  return runs;
}

/**
 * Lecturas recientes de un nodo para `GET /telemetry/recent`, en orden cronológico.
 *
 * @param {object} state
 * @param {string} nodeId
 * @param {{ limit: number, after?: string | null }} options `after` excluye las lecturas
 *   hasta esa fecha (ISO 8601), para pedir solo lo nuevo.
 */
export function recentReadings(state, nodeId, { limit, after }) {
  const afterMs = after ? Date.parse(after) : -Infinity;
  const readings = state.live.nodes[nodeId].readings
    .filter((reading) => Date.parse(reading.ts) > afterMs)
    .slice(-limit);
  return { node_id: nodeId, interval_s: LIVE_INTERVAL_S, readings };
}

/**
 * Lecturas recibidas en la última hora y pérdida de datos según los huecos en `seq`.
 *
 * @returns {{ readings_last_hour: number, packet_loss_pct: number | null }}
 */
export function linkQuality(state, nodeId, now) {
  const fromMs = now.getTime() - HOUR_MS;
  const received = state.live.nodes[nodeId].readings.filter(
    (reading) => Date.parse(reading.ts) > fromMs,
  );
  if (received.length < 2) return { readings_last_hour: received.length, packet_loss_pct: null };
  const sent = received.at(-1).seq - received[0].seq + 1;
  return {
    readings_last_hour: received.length,
    packet_loss_pct: round1((1 - received.length / sent) * 100),
  };
}

/**
 * Fracción (0–1) de las lecturas con luz de la última hora, como la entrada `light_detected`
 * del modelo (datos-api.md, `GET /analysis/runs`).
 *
 * @param {{ light_detected: boolean | null }[]} readings Lecturas guardadas del nodo.
 * @returns {number | null} `null` si ninguna lectura trae la luz.
 */
function lightShare(readings) {
  const known = readings.filter((reading) => typeof reading.light_detected === 'boolean');
  if (known.length === 0) return null;
  const lit = known.filter((reading) => reading.light_detected).length;
  return Math.round((lit / known.length) * 100) / 100;
}
