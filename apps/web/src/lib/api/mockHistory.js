/**
 * Histórico simulado por nodo para `GET /telemetry/history`, coherente con lo que pasa en
 * vivo: termina en la lectura actual del nodo, la humedad del suelo sube con cada riego del
 * registro y se seca entre riegos, y un nodo desconectado no tiene puntos desde que se cayó.
 * No es la lógica real: solo imita lo justo para que la reproducción de la consola tenga
 * sentido.
 */
import { LIGHT_KEY, dailyTarget, daylightFraction, lightPoint } from './mockData';

const MINUTE_MS = 60_000;
const HOUR_MS = 60 * MINUTE_MS;
const DAY_MS = 24 * HOUR_MS;
/** Hasta este largo la API agrupa cada 5 min (`FIVE_MINUTES_UP_TO` del core). */
const FIVE_MINUTE_POINTS_UP_TO_MS = 6 * HOUR_MS;
const INTERVAL_NAMES = { [5 * MINUTE_MS]: '5m', [HOUR_MS]: '1h', [DAY_MS]: '1d' };
/** Mismos ritmos de ejemplo que el motor en vivo (mockLive.js). */
const SOIL_DRYING_PCT_PER_MIN = 0.02;
const SOIL_WETTING_PCT_PER_MIN = 1.5;
const SOIL_LIMITS_PCT = [12, 85];
/** Oscilación diaria pequeña de la humedad del suelo (riego y evaporación dominan). */
const SOIL_DAILY_SWING_PCT = 1.5;
/** Diferencias de ejemplo del Lote sur, más bajo y sombreado, frente al Lote norte. */
const NODE_OFFSETS = {
  'nodo-02': { air_temperature_c: -1.8, air_humidity_pct: 6 },
};
/** Parte de las horas de sol en que el LDR del Lote sur, a la sombra, alcanza su umbral. */
const NODE_LIGHT_SHARE = { 'nodo-02': 0.85 };
const round1 = (value) => Math.round(value * 10) / 10;
const clamp = (value, [min, max]) => Math.min(max, Math.max(min, value));

/** Riegos del nodo que abrieron la válvula, con su inicio y fin en ms. */
function openedIrrigations(commands, nodeId) {
  return commands
    .filter((item) => item.node_id === nodeId && item.action === 'start')
    .filter((item) => item.status === 'completed' || item.status === 'accepted')
    .map((item) => {
      const start = Date.parse(item.issued_at);
      return { start, end: start + item.duration_s * 1000 };
    });
}

/** Puntos de humedad del suelo que ganó un riego entre `from` y `to` (ms). */
function wettingBetween(irrigation, from, to) {
  const overlap = Math.min(to, irrigation.end) - Math.max(from, irrigation.start);
  return overlap > 0 ? (overlap / MINUTE_MS) * SOIL_WETTING_PCT_PER_MIN : 0;
}

/**
 * Humedad del suelo en `at`, contando hacia atrás desde la lectura de referencia: antes de
 * cada riego el suelo estaba más seco por lo que ese riego le sumó, y entre riegos se seca.
 */
function soilAt(anchor, irrigations, at) {
  const minutes = (anchor.at - at) / MINUTE_MS;
  const wetted = irrigations.reduce((sum, item) => sum + wettingBetween(item, at, anchor.at), 0);
  const swing = SOIL_DAILY_SWING_PCT * Math.cos(((new Date(at).getHours() - 6) / 24) * 2 * Math.PI);
  return clamp(anchor.value + minutes * SOIL_DRYING_PCT_PER_MIN - wetted + swing, SOIL_LIMITS_PCT);
}

/**
 * Paso de los puntos según el largo del rango, el mismo de la API (`choose_interval` en
 * `domains/telemetry/history.py`): 5 min hasta 6 h, 1 h hasta 7 días y 1 d después. Con
 * puntos horarios, las gráficas de 1 h y 6 h quedaban en puntos sueltos.
 *
 * @param {number} spanMs
 * @returns {number}
 */
const historyStepMs = (spanMs) =>
  spanMs <= FIVE_MINUTE_POINTS_UP_TO_MS ? 5 * MINUTE_MS : spanMs <= 7 * DAY_MS ? HOUR_MS : DAY_MS;

/**
 * Serie agregada de un nodo entre dos fechas (1 h hasta 7 días, 1 d después).
 *
 * @param {object} state Estado del simulador (`devices`, `commands`, `live`).
 * @param {string} nodeId
 * @param {string} variable Clave de SENSOR_VARIABLES.
 * @param {Date} from
 * @param {Date} to
 * @param {Date} now
 * @returns {{ interval: string, points: { ts: string, avg: number, min: number, max: number }[] }}
 */
export function buildNodeHistory(state, nodeId, variable, from, to, now) {
  const device = state.devices.find((item) => item.node_id === nodeId);
  const stepMs = historyStepMs(to - from);
  // No hay datos del futuro ni de cuando el nodo estaba desconectado.
  const until = Math.min(
    to.getTime(),
    device.online ? now.getTime() : Date.parse(device.last_seen_at),
  );
  const anchor = {
    at: until,
    value: state.live?.nodes[nodeId]?.soil ?? device.latest_reading.soil_moisture_pct,
  };
  const irrigations = openedIrrigations(state.commands, nodeId);
  const offset = NODE_OFFSETS[nodeId]?.[variable] ?? 0;
  const points = [];
  for (let ts = from.getTime(); ts <= until; ts += stepMs) {
    if (variable === LIGHT_KEY) {
      const share = NODE_LIGHT_SHARE[nodeId] ?? 1;
      points.push(lightPoint(ts, daylightFraction(ts, ts + stepMs) * share));
      continue;
    }
    const avg =
      variable === 'soil_moisture_pct'
        ? soilAt(anchor, irrigations, ts)
        : Math.max(0, dailyTarget(variable, new Date(ts)) + offset);
    const spread = Math.abs(avg) * 0.04;
    points.push({
      ts: new Date(ts).toISOString(),
      avg: round1(avg),
      min: round1(Math.max(0, avg - spread)),
      max: round1(avg + spread),
    });
  }
  return { interval: INTERVAL_NAMES[stepMs], points };
}

/** Aguacero de ejemplo de cada tarde (hora local de inicio y mm de cada hora). */
const AFTERNOON_SHOWER = { startHour: 15, mm: [0.4, 3.8, 1.2] };
// ET0 de ejemplo: cero de noche y una campana de día con 0,45 mm/h a mediodía, del orden de
// los 3 a 4 mm diarios de un valle andino como el de Piedecuesta.
const ET0_PEAK_MM = 0.45;
const DAYLIGHT = { start: 6, end: 18 };

const sampleEt0 = (hour) =>
  hour < DAYLIGHT.start || hour >= DAYLIGHT.end
    ? 0
    : Number(
        (
          ET0_PEAK_MM *
          Math.sin((Math.PI * (hour - DAYLIGHT.start + 0.5)) / (DAYLIGHT.end - DAYLIGHT.start))
        ).toFixed(2),
      );

/**
 * Lluvia simulada por hora para `GET /weather/hours`: un aguacero cada tarde, como en la
 * temporada de lluvias de Santander. Solo horas ya terminadas, igual que la API.
 *
 * @param {string} from ISO.
 * @param {string} to ISO.
 * @param {Date} now
 * @returns {{ hour: string, precipitation_mm: number, et0_mm: number }[]}
 */
export function buildWeatherHours(from, to, now) {
  const hours = [];
  const last = Math.min(Date.parse(to), now.getTime());
  for (let end = Math.ceil(Date.parse(from) / HOUR_MS) * HOUR_MS; end <= last; end += HOUR_MS) {
    const localHour = new Date(end - HOUR_MS).getHours();
    hours.push({
      hour: new Date(end).toISOString(),
      precipitation_mm: AFTERNOON_SHOWER.mm[localHour - AFTERNOON_SHOWER.startHour] ?? 0,
      et0_mm: sampleEt0(localHour),
    });
  }
  return hours;
}
