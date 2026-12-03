/**
 * Datos simulados con la forma exacta de docs/diseno/datos-api.md. Los valores imitan
 * contracts/examples/telemetry.json para que la maqueta se vea como el sistema real.
 */
import { createUseCaseSeeds } from './mockSeeds';

const MINUTE_MS = 60_000;
const HOUR_MS = 60 * MINUTE_MS;
const DAY_MS = 24 * HOUR_MS;

/** Caudal de ejemplo de una mini bomba de prototipo, en litros por minuto. */
const FLOW_EXAMPLE_L_PER_MIN = 6.2;

/** Días hacia atrás con riegos en el registro simulado (lo que cubre la vista de 7 días). */
const PAST_IRRIGATION_DAYS = 7;

/** Patrón diario de cada variable: valor medio, amplitud y hora del pico (0–23). */
const DAILY_PATTERNS = {
  soil_moisture_pct: { base: 40, amplitude: 8, peakHour: 6 },
  air_temperature_c: { base: 22, amplitude: 5, peakHour: 14 },
  air_humidity_pct: { base: 72, amplitude: 14, peakHour: 5 },
};

/** Luz del módulo LDR (sí/no, telemetry.v2): `light_detected`, sin patrón numérico. */
export const LIGHT_KEY = 'light_detected';
/** Horas de luz de ejemplo: cerca del ecuador el día va casi todo el año de 6:00 a 18:00. */
const DAYLIGHT_HOURS = { from: 6, to: 18 };
/** Cada cuánto se muestrea la luz para calcular la fracción de un intervalo, en minutos. */
const LIGHT_SAMPLE_MIN = 5;

/**
 * Estado inicial del servidor simulado. Se crea de nuevo en cada carga de la página (y en
 * cada prueba) para que los cambios no se arrastren.
 *
 * @param {Date} [now]
 */
export function createMockState(now = new Date()) {
  const ago = (minutes) => new Date(now.getTime() - minutes * MINUTE_MS).toISOString();
  const commands = [
    command('c-3', 'nodo-01', 'start', 600, 'automatic', ago(26 * 60), 'completed', null),
    command('c-2', 'nodo-01', 'start', 180, 'manual', ago(2 * 24 * 60), 'rejected', 'Sin agua'),
    command('c-1', 'nodo-02', 'start', 300, 'manual', ago(3 * 24 * 60), 'completed', null),
    ...pastIrrigations(now),
  ].sort((a, b) => b.issued_at.localeCompare(a.issued_at));
  const weather = {
    farm_id: 'finca-uts',
    date: now.toISOString().slice(0, 10),
    precipitation_mm: 4.2,
    precipitation_probability_pct: 65,
    source: 'open-meteo',
    fetched_at: ago(150),
  };

  return {
    farms: [
      {
        id: 'finca-uts',
        name: 'Finca UTS',
        municipality: 'Piedecuesta, Santander',
        latitude: 7.0811,
        longitude: -73.0498,
      },
    ],
    devices: [
      {
        node_id: 'nodo-01',
        farm_id: 'finca-uts',
        name: 'Nodo 01',
        lot: 'Lote norte',
        latitude: 7.0813,
        longitude: -73.0501,
        online: true,
        last_seen_at: ago(2),
        firmware_version: '0.1.0',
        valve_open: false,
        rssi_dbm: -67,
        latest_reading: {
          ts: ago(2),
          stale: false,
          soil_moisture_pct: 38.5,
          air_temperature_c: 24.1,
          air_humidity_pct: 71.0,
          light_detected: true,
          sensors: { soil_moisture_1_pct: 37.9, soil_moisture_2_pct: 39.1 },
        },
      },
      {
        node_id: 'nodo-02',
        farm_id: 'finca-uts',
        name: 'Nodo 02',
        lot: 'Lote sur',
        latitude: 7.0806,
        longitude: -73.0494,
        online: false,
        last_seen_at: ago(148),
        firmware_version: '0.1.0',
        valve_open: false,
        rssi_dbm: -84,
        latest_reading: {
          ts: ago(148),
          stale: true,
          soil_moisture_pct: 29.4,
          air_temperature_c: 19.8,
          air_humidity_pct: 83.0,
          light_detected: null,
          sensors: { soil_moisture_1_pct: 28.7, soil_moisture_2_pct: 30.1 },
        },
      },
    ],
    weather,
    ...createUseCaseSeeds(now, weather),
    irrigationSettings: {
      'nodo-01': {
        automatic_mode: true,
        max_duration_s: 3600,
        active_command: null,
        water_today_l: waterToday(commands, 'nodo-01', now),
        // Lo calcula el core con el pronóstico de 24 h; aquí, el mismo 65 % del clima.
        rain_probability_pct: weather.precipitation_probability_pct,
        rain_blocks_irrigation: false,
      },
      'nodo-02': {
        automatic_mode: false,
        max_duration_s: 3600,
        active_command: null,
        water_today_l: waterToday(commands, 'nodo-02', now),
        rain_probability_pct: weather.precipitation_probability_pct,
        rain_blocks_irrigation: false,
      },
    },
    commands,
    alerts: [
      {
        id: 89,
        kind: 'anomaly',
        node_id: 'nodo-01',
        severity: 'warning',
        title: 'La sonda del suelo parece trabada en Nodo 01',
        description:
          'La humedad del suelo marca 43,2 % sin moverse desde hace 8 horas, y un suelo real siempre cambia un poco. Revise que la sonda siga enterrada y bien conectada. Mientras tanto, el riego automático no riega solo en este nodo; el riego desde la app sigue disponible.',
        status: 'new',
        created_at: ago(40),
        updated_at: ago(40),
        check_key: 'soil_stuck',
        model_version: 'quality-0.1.0',
        evidence: { hours: 8, soil_moisture_pct: 43.2 },
        feedback: null,
        feedback_at: null,
      },
      {
        id: 88,
        node_id: 'nodo-02',
        severity: 'critical',
        title: 'Nodo 02 se desconectó',
        description:
          'Desde hace más de 2 horas el nodo no se comunica: mientras tanto no llegan sus lecturas ni se le pueden enviar riegos. Revise que tenga corriente y señal de Wi-Fi.',
        status: 'new',
        created_at: ago(133),
        updated_at: ago(133),
      },
      {
        id: 87,
        node_id: 'nodo-01',
        severity: 'warning',
        title: 'Humedad del suelo baja',
        description: 'La humedad del suelo del Nodo 01 bajó de 25 % durante la madrugada.',
        status: 'seen',
        created_at: ago(320),
        updated_at: ago(300),
      },
      {
        id: 85,
        node_id: 'nodo-01',
        severity: 'info',
        title: 'Riego automático completado',
        description: 'El Nodo 01 regó 10 min según la recomendación del modelo.',
        status: 'resolved',
        created_at: ago(26 * 60),
        updated_at: ago(25 * 60),
      },
    ],
    manualReadings: [
      manualPh(12, 'nodo-01', 6.2, ago(2 * 24 * 60), 'Muestra a 20 cm'),
      manualPh(11, 'nodo-02', 5.8, ago(9 * 24 * 60), null),
      manualPh(10, 'nodo-01', 6.0, ago(16 * 24 * 60), null),
    ],
  };
}

/**
 * Riegos de hoy (si ya pasó su hora) y de los siete días anteriores: el Nodo 01 riega solo
 * cada madrugada y el Nodo 02 a mano cada dos días. Dan forma a la curva de humedad que
 * reproduce la línea de tiempo; así cualquier ventana de 24 h tiene al menos un riego.
 */
function pastIrrigations(now) {
  const irrigations = [];
  for (let day = 0; day <= PAST_IRRIGATION_DAYS; day += 1) {
    const morning = new Date(now);
    morning.setDate(morning.getDate() - day);
    morning.setHours(5, 30, 0, 0);
    if (morning >= now) continue;
    irrigations.push(
      command(
        `a-${day}`,
        'nodo-01',
        'start',
        1200,
        'automatic',
        morning.toISOString(),
        'completed',
        null,
      ),
    );
    // Hoy no: el Nodo 02 está desconectado desde hace unas horas.
    if (day > 0 && day % 2 === 0) {
      morning.setHours(7, 15, 0, 0);
      irrigations.push(
        command(
          `m-${day}`,
          'nodo-02',
          'start',
          900,
          'manual',
          morning.toISOString(),
          'completed',
          null,
        ),
      );
    }
  }
  return irrigations;
}

/** Litros de los riegos terminados hoy en un nodo (lo que reporta `water_today_l`). */
function waterToday(commands, nodeId, now) {
  const midnight = new Date(now);
  midnight.setHours(0, 0, 0, 0);
  const liters = commands
    .filter((item) => item.node_id === nodeId && item.status === 'completed')
    .filter((item) => Date.parse(item.issued_at) >= midnight.getTime())
    .reduce((total, item) => total + item.water_volume_l, 0);
  return Math.round(liters * 10) / 10;
}

function command(id, nodeId, action, durationS, origin, issuedAt, status, detail) {
  return {
    command_id: id,
    node_id: nodeId,
    action,
    duration_s: durationS,
    origin,
    issued_at: issuedAt,
    status,
    detail,
    requested_by: origin === 'manual' ? 'Ana Pérez' : null,
    water_volume_l: status === 'completed' ? waterFor(durationS) : status === 'rejected' ? 0 : null,
  };
}

/**
 * Litros que marcaría el caudalímetro en un riego de `durationS` segundos. El
 * caudal es un valor de ejemplo; el real lo medirá el sensor de flujo.
 */
export function waterFor(durationS) {
  return Math.round((durationS / 60) * FLOW_EXAMPLE_L_PER_MIN * 10) / 10;
}

function manualPh(id, nodeId, value, measuredAt, notes) {
  return {
    id,
    node_id: nodeId,
    variable: 'soil_ph',
    value,
    measured_at: measuredAt,
    notes,
    created_by: 'Ana Pérez',
  };
}

/**
 * Serie agregada de una variable de sensor entre dos fechas, con un ciclo diario suave.
 * Usa 1 h hasta 7 días y 1 d para rangos mayores, como propone datos-api.md.
 *
 * @param {string} variable Clave de SENSOR_VARIABLES.
 * @param {Date} from
 * @param {Date} to
 */
export function buildSensorHistory(variable, from, to) {
  const pattern = DAILY_PATTERNS[variable];
  const stepMs = to - from > 7 * DAY_MS ? DAY_MS : HOUR_MS;
  const points = [];
  for (let ts = from.getTime(); ts <= to.getTime(); ts += stepMs) {
    if (variable === LIGHT_KEY) {
      points.push(lightPoint(ts, daylightFraction(ts, ts + stepMs)));
      continue;
    }
    const avg = dailyTarget(variable, new Date(ts));
    const spread = pattern.amplitude * 0.15;
    points.push({
      ts: new Date(ts).toISOString(),
      avg: round(avg),
      min: round(Math.max(0, avg - spread)),
      max: round(avg + spread),
    });
  }
  return { interval: stepMs === DAY_MS ? '1d' : '1h', points };
}

/**
 * Valor esperado de una variable a esa hora según su ciclo diario (hora local con
 * minutos, para que la curva sea continua). Lo usan el histórico y el motor en vivo.
 *
 * @param {string} variable Clave de SENSOR_VARIABLES.
 * @param {Date} at
 * @returns {number}
 */
export function dailyTarget(variable, at) {
  const pattern = DAILY_PATTERNS[variable];
  const hour = at.getHours() + at.getMinutes() / 60;
  const wave = Math.cos(((hour - pattern.peakHour) / 24) * 2 * Math.PI);
  return Math.max(0, pattern.base + pattern.amplitude * wave);
}

/**
 * Si el LDR ve luz a esa hora (hora local, como `dailyTarget`).
 *
 * @param {Date} at
 * @returns {boolean}
 */
export function isDaylight(at) {
  const hour = at.getHours();
  return hour >= DAYLIGHT_HOURS.from && hour < DAYLIGHT_HOURS.to;
}

/**
 * Fracción (0–1) de las lecturas con luz entre dos instantes, como agrega el core
 * `light_detected` en el histórico y los reportes.
 *
 * @param {number} fromMs
 * @param {number} toMs
 * @returns {number}
 */
export function daylightFraction(fromMs, toMs) {
  let total = 0;
  let lit = 0;
  for (let ts = fromMs; ts < toMs; ts += LIGHT_SAMPLE_MIN * MINUTE_MS) {
    total += 1;
    if (isDaylight(new Date(ts))) lit += 1;
  }
  return total === 0 ? 0 : lit / total;
}

/**
 * Punto agregado de la luz con la forma de la API: `avg` es la fracción con luz y `min` y
 * `max` valen 0 o 1 (datos-api.md, `GET /telemetry/history`).
 *
 * @param {number} tsMs Inicio del intervalo.
 * @param {number} fraction Fracción 0–1 de lecturas con luz.
 */
export function lightPoint(tsMs, fraction) {
  return {
    ts: new Date(tsMs).toISOString(),
    avg: Math.round(fraction * 100) / 100,
    min: fraction >= 1 ? 1 : 0,
    max: fraction > 0 ? 1 : 0,
  };
}

/** Promedio, mínimo y máximo de una serie de puntos agregados. */
export function summarize(points) {
  if (points.length === 0) return { avg: null, min: null, max: null };
  const total = points.reduce((sum, point) => sum + point.avg, 0);
  return {
    avg: round(total / points.length),
    min: Math.min(...points.map((point) => point.min)),
    max: Math.max(...points.map((point) => point.max)),
  };
}

function round(value) {
  return Math.round(value * 10) / 10;
}
