/**
 * Línea de tiempo de la consola: rangos, velocidades de reproducción y cómo leer, en un
 * instante dado, lo que ya devolvió la API (series agregadas y registro de riegos). Solo
 * interpola y ordena para dibujar; ninguna decisión del sistema sale de aquí.
 */

const MINUTE_MS = 60_000;
const HOUR_MS = 60 * MINUTE_MS;
const DAY_MS = 24 * HOUR_MS;

/**
 * Ventanas que se pueden reproducir. `stepMs` es el paso de los puntos que devuelve la API para
 * esa ventana (datos-api.md): 1 h hasta 7 días.
 */
export const TIMELINE_RANGES = [
  { value: '24h', label: '24 h', ms: DAY_MS, stepMs: HOUR_MS },
  { value: '7d', label: '7 días', ms: 7 * DAY_MS, stepMs: HOUR_MS },
];

/**
 * Ventanas de las gráficas de las páginas (Nodos, ficha del nodo, Riego, Análisis). Hasta 6 h
 * la API da puntos de 5 min, así que la última hora se ve con detalle y no en uno o dos puntos.
 */
export const TREND_RANGES = [
  { value: '1h', label: '1 h', ms: HOUR_MS, stepMs: 5 * MINUTE_MS },
  { value: '6h', label: '6 h', ms: 6 * HOUR_MS, stepMs: 5 * MINUTE_MS },
  ...TIMELINE_RANGES,
];

/**
 * [PROVISIONAL] Ventana con que abren las gráficas: 6 h a puntos de 5 min muestra cómo va el
 * día con detalle; en 24 h un nodo recién conectado era una raya en el borde derecho.
 */
export const DEFAULT_TREND_RANGE = '6h';

/**
 * Pasos sin dato que corta una línea: con tres puntos seguidos sin lectura el nodo estaba
 * desconectado. A 1 h sale 3 h, cerca de las 2 h de MAX_GAP_MS que ya usa la consola.
 */
const GAP_STEPS = 3;

/**
 * Hueco máximo entre dos puntos de una ventana para unirlos con una línea.
 *
 * @param {{ stepMs: number }} range
 * @returns {number}
 */
export const gapOf = (range) => Math.max(GAP_STEPS * range.stepMs, 15 * MINUTE_MS);

/** Velocidades de reproducción: cuánto tiempo de la finca pasa por cada segundo real. */
export const PLAYBACK_SPEEDS = [
  { value: 60, label: '1 min/s' },
  { value: 600, label: '10 min/s' },
  { value: 3600, label: '1 h/s' },
  { value: 21_600, label: '6 h/s' },
];

/**
 * Si entre el instante pedido y el último punto hay más de esto, no hay dato: el nodo
 * estaba desconectado. Dos puntos horarios perdidos seguidos ya son un hueco.
 */
export const MAX_GAP_MS = 2 * HOUR_MS;

/** Estados de una orden de encendido en los que la válvula llegó a abrirse. */
const OPENED_STATUSES = ['accepted', 'completed'];

/**
 * Busca un rango por su clave.
 *
 * @param {string} value
 */
export const getRange = (value) =>
  TREND_RANGES.find((range) => range.value === value) ?? TIMELINE_RANGES[0];

/**
 * Valor de una serie en el instante `at`, interpolando entre los dos puntos vecinos.
 *
 * @param {{ ts: string }[] | undefined} points Puntos en orden cronológico.
 * @param {number} at Milisegundos.
 * @param {string} [key='avg']
 * @param {number} [maxGapMs] Más separación que esto entre dos puntos es un hueco sin dato.
 * @returns {number | null} `null` si no hay datos cerca de ese instante.
 */
export function sampleSeries(points, at, key = 'avg', maxGapMs = MAX_GAP_MS) {
  if (!points?.length) return null;
  const times = points.map((point) => Date.parse(point.ts));
  if (at < times[0]) return null;
  const last = times.length - 1;
  if (at >= times[last]) return at - times[last] > maxGapMs ? null : points[last][key];
  const next = times.findIndex((time) => time > at);
  const previous = next - 1;
  const span = times[next] - times[previous];
  if (span > maxGapMs) return null;
  const weight = (at - times[previous]) / span;
  const from = points[previous][key];
  const to = points[next][key];
  if (typeof from !== 'number' || typeof to !== 'number') return null;
  return from + (to - from) * weight;
}

const commandEnd = (command, commands) => {
  const start = Date.parse(command.issued_at);
  const planned = start + command.duration_s * 1000;
  const stop = commands
    .filter((item) => item.action === 'stop' && item.node_id === command.node_id)
    .map((item) => Date.parse(item.issued_at))
    .filter((time) => time > start && time < planned)
    .sort((a, b) => a - b)[0];
  return stop ?? planned;
};

/**
 * Riego que estaba corriendo en un nodo en el instante `at`, según el registro de órdenes.
 *
 * @param {object[] | undefined} commands Respuesta de `/irrigation/commands`.
 * @param {string} nodeId
 * @param {number} at
 * @returns {{ command: object, startedAt: number, endsAt: number } | null}
 */
export function irrigationAt(commands, nodeId, at) {
  if (!commands) return null;
  for (const command of commands) {
    if (command.node_id !== nodeId || command.action !== 'start') continue;
    if (!OPENED_STATUSES.includes(command.status)) continue;
    const startedAt = Date.parse(command.issued_at);
    const endsAt = commandEnd(command, commands);
    if (at >= startedAt && at < endsAt) return { command, startedAt, endsAt };
  }
  return null;
}

/**
 * Litros aplicados entre `from` y `at`, según los litros medidos de cada riego. Un riego
 * a medio camino suma la parte proporcional, para que la curva suba mientras corre.
 *
 * @param {object[] | undefined} commands
 * @param {number} from
 * @param {number} at
 * @param {string} [nodeId] Sin nodo, suma toda la finca.
 * @returns {number}
 */
export function waterAppliedBetween(commands, from, at, nodeId) {
  if (!commands) return 0;
  return commands
    .filter((command) => command.action === 'start' && typeof command.water_volume_l === 'number')
    .filter((command) => !nodeId || command.node_id === nodeId)
    .reduce((total, command) => {
      const startedAt = Date.parse(command.issued_at);
      const endsAt = commandEnd(command, commands);
      const overlap = Math.min(at, endsAt) - Math.max(from, startedAt);
      if (overlap <= 0) return total;
      return total + command.water_volume_l * (overlap / (endsAt - startedAt));
    }, 0);
}

/**
 * Serie acumulada de agua aplicada, con un punto cada `stepMs`.
 *
 * @param {object[] | undefined} commands
 * @param {number} from
 * @param {number} to
 * @param {number} [stepMs]
 * @returns {{ ts: string, avg: number }[]}
 */
export function cumulativeWaterSeries(commands, from, to, stepMs = (to - from) / 96) {
  const points = [];
  for (let at = from; at <= to; at += stepMs) {
    points.push({ ts: new Date(at).toISOString(), avg: waterAppliedBetween(commands, from, at) });
  }
  return points;
}

/**
 * Marcas del eje de tiempo: cada 3 h en 24 h y cada día en 7 días.
 *
 * @param {number} from
 * @param {number} to
 * @returns {{ at: number, major: boolean }[]} `major` es medianoche (cambio de día).
 */
export function timeTicks(from, to) {
  const stepMs = to - from > 2 * DAY_MS ? 12 * HOUR_MS : 3 * HOUR_MS;
  const first = new Date(from);
  first.setMinutes(0, 0, 0);
  const ticks = [];
  for (let at = first.getTime(); at <= to; at += HOUR_MS) {
    const date = new Date(at);
    if (at < from || date.getHours() % (stepMs / HOUR_MS) !== 0) continue;
    ticks.push({ at, major: date.getHours() === 0 });
  }
  return ticks;
}

/**
 * Posición de un instante dentro de la ventana, de 0 a 1.
 *
 * @param {number} at
 * @param {number} from
 * @param {number} to
 */
export const positionOf = (at, from, to) => Math.min(1, Math.max(0, (at - from) / (to - from)));

/**
 * Parte de la barra (%) junto a cada borde en la que la burbuja del cabezal se ancla hacia
 * adentro: centrada sobre el borde se salía de la pantalla del celular (8 px a 390 px).
 */
export const BUBBLE_EDGE_PCT = 12;

/**
 * Hacia dónde se ancla la burbuja del cabezal según su posición en la barra.
 *
 * @param {number} headPct Posición del cabezal, de 0 a 100.
 * @returns {'start' | 'center' | 'end'}
 */
export function bubbleAnchor(headPct) {
  if (headPct > 100 - BUBBLE_EDGE_PCT) return 'end';
  if (headPct < BUBBLE_EDGE_PCT) return 'start';
  return 'center';
}

/**
 * Estado de cada nodo en el instante que muestra la consola. En vivo es lo que devolvió
 * `/devices`; en reproducción sale de la serie horaria y del registro de riegos. Un nodo sin
 * dato en ese instante se muestra desconectado.
 *
 * @param {{
 *   devices: object[],
 *   series: Record<string, Record<string, { ts: string, avg: number }[]>>,
 *   commands?: object[],
 *   at: number,
 *   live: boolean,
 * }} sources
 * @returns {{
 *   node_id: string, name: string, lot?: string, online: boolean, irrigating: boolean,
 *   soil: number | null, temp: number | null, humidity: number | null, readingAt?: string,
 * }[]}
 */
export function nodeSnapshots({ devices, series, commands, at, live }) {
  return devices.map((device) => {
    const base = { node_id: device.node_id, name: device.name, lot: device.lot };
    if (live) {
      const reading = device.latest_reading ?? {};
      return {
        ...base,
        online: device.online,
        irrigating: device.valve_open,
        soil: reading.soil_moisture_pct ?? null,
        temp: reading.air_temperature_c ?? null,
        humidity: reading.air_humidity_pct ?? null,
        readingAt: reading.ts,
      };
    }
    const nodeSeries = series[device.node_id] ?? {};
    const soil = sampleSeries(nodeSeries.soil_moisture_pct, at);
    return {
      ...base,
      online: soil !== null,
      irrigating: Boolean(irrigationAt(commands, device.node_id, at)),
      soil,
      temp: sampleSeries(nodeSeries.air_temperature_c, at),
      humidity: sampleSeries(nodeSeries.air_humidity_pct, at),
    };
  });
}

/** Pasos posibles entre marcas del eje de tiempo de las gráficas de las páginas. */
const TICK_STEPS_MS = [10, 15, 30, 60, 120, 180, 360, 720, 1440].map(
  (minutes) => minutes * MINUTE_MS,
);
/** Marcas del eje de tiempo que caben sin pisarse en una gráfica a todo el ancho. */
const TARGET_TICKS = 6;

/**
 * Marcas del eje de tiempo para cualquier ventana, de 1 h a 7 días: cada 10 min en la última
 * hora, cada hora en 6 h, cada 3 o 4 h en un día y cada día en una semana. Caen en horas
 * redondas de la hora local; `major` marca la medianoche, donde se escribe la fecha.
 *
 * @param {number} from
 * @param {number} to
 * @returns {{ at: number, major: boolean }[]}
 */
export function trendTicks(from, to) {
  const stepMs =
    TICK_STEPS_MS.find((step) => (to - from) / step <= TARGET_TICKS) ?? TICK_STEPS_MS.at(-1);
  const first = new Date(from);
  first.setHours(0, 0, 0, 0);
  const ticks = [];
  for (let at = first.getTime(); at <= to; at += Math.min(stepMs, HOUR_MS)) {
    const date = new Date(at);
    const minutes = date.getHours() * 60 + date.getMinutes();
    if (at < from || minutes % (stepMs / MINUTE_MS) !== 0) continue;
    ticks.push({ at, major: minutes === 0 });
  }
  return ticks;
}
