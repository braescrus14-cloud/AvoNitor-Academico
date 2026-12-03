/**
 * Servidor simulado de la API para revisar la maqueta sin backend (`VITE_USE_MOCKS=true`).
 * Responde las rutas de docs/diseno/datos-api.md con sus mismos códigos de error. No es la
 * lógica real: el core es quien decide; aquí solo se imita lo justo para navegar.
 */
import { ApiError } from './client';
import { getVariable } from '@/lib/variables';

import { createAlertRuleRoutes, createAlertRuleSeeds } from './mockAlertRules';
import { LIGHT_KEY, createMockState, summarize } from './mockData';
import { createFarmSetupRoutes, createPlotSeeds } from './mockFarmSetup';
import { createHandWateringRoutes } from './mockHandWaterings';
import { buildNodeHistory, buildWeatherHours } from './mockHistory';
import {
  activeWaterL,
  expireFinishedIrrigation,
  startIrrigation,
  stopIrrigation,
} from './mockIrrigation';
import { advanceLive, createLiveState, recentReadings } from './mockLive';
import { LIST_LIMIT_MAX } from './limits';
import { createNodeConnectionRoutes } from './mockNodeConnection';
import { createUseCaseRoutes } from './mockUseCaseRoutes';
import { createWaterRoutes } from './mockWater';

/** Retardo artificial para que se vean los estados de carga, como en una red móvil. */
const MOCK_LATENCY_MS = 300;
const PH_MIN = 0;
const PH_MAX = 14;
const NOTES_MAX_LENGTH = 200;
/** Lecturas máximas por consulta de `/telemetry/recent`: una hora a 5 s. */
const RECENT_LIMIT_MAX = 720;
const RECENT_LIMIT_DEFAULT = 60;
const LIST_LIMIT_DEFAULT = 20;
/** Usuario que firma las acciones mientras no hay sesión real en el simulador. */
const MOCK_USER_NAME = 'Ana Pérez';

/** Datos semilla más el estado en vivo (una hora de lecturas previas por nodo). */
function createSimulation(now) {
  const simulation = createMockState(now);
  simulation.alertRules = createAlertRuleSeeds();
  simulation.plots = createPlotSeeds(simulation.devices);
  createLiveState(simulation, now);
  return simulation;
}

let state = createSimulation(new Date());

/** Reinicia los datos simulados; lo usan las pruebas para no depender del orden. */
export function resetMockState(now = new Date()) {
  state = createSimulation(now);
}

const routes = [
  ['POST', /^\/auth\/login$/, login],
  ['POST', /^\/auth\/password$/, changePassword],
  ['GET', /^\/farms$/, () => state.farms],
  ['GET', /^\/devices$/, listDevices],
  ['GET', /^\/weather\/today$/, () => state.weather],
  [
    'GET',
    /^\/weather\/hours$/,
    ({ query }) => ({
      farm_id: state.weather.farm_id,
      hours: buildWeatherHours(query.get('from'), query.get('to'), new Date()),
    }),
  ],
  ['GET', /^\/telemetry\/history$/, getHistory],
  ['GET', /^\/telemetry\/recent$/, getRecentReadings],
  ['GET', /^\/telemetry\/manual-readings$/, listManualReadings],
  ['POST', /^\/telemetry\/manual-readings$/, createManualReading],
  ['GET', /^\/telemetry\/soil-calibration$/, getSoilCalibration],
  ['PUT', /^\/telemetry\/soil-calibration$/, setSoilCalibration],
  ['DELETE', /^\/telemetry\/soil-calibration$/, resetSoilCalibration],
  ['GET', /^\/irrigation\/nodes\/([\w-]+)$/, getIrrigationStatus],
  ['POST', /^\/irrigation\/nodes\/([\w-]+)\/commands$/, sendCommand],
  ['PATCH', /^\/irrigation\/nodes\/([\w-]+)\/settings$/, updateSettings],
  ['GET', /^\/irrigation\/commands$/, listCommands],
  ...createHandWateringRoutes({ getState: () => state, fail, userName: MOCK_USER_NAME }),
  ['GET', /^\/alerts$/, listAlerts],
  ['POST', /^\/alerts\/displayed$/, markAlertsDisplayed],
  ['PATCH', /^\/alerts\/(\d+)$/, updateAlert],
  ['POST', /^\/alerts\/(\d+)\/feedback$/, answerAlertFeedback],
  ...createAlertRuleRoutes({ getState: () => state, fail }),
  ...createUseCaseRoutes({ getState: () => state, fail, listLimit }),
  ...createFarmSetupRoutes({ getState: () => state, fail }),
  ...createWaterRoutes({ getState: () => state, fail }),
  ...createNodeConnectionRoutes({ getState: () => state, fail }),
];

/**
 * Misma firma que `apiFetch`: recibe la ruta relativa a `/api/v1` y las opciones de fetch.
 *
 * @param {string} path
 * @param {RequestInit} [options]
 * @param {{ latencyMs?: number }} [config]
 * @returns {Promise<any>} Una copia de la respuesta, para que la vista no mute el estado.
 * @throws {ApiError}
 */
export async function mockFetch(path, options = {}, { latencyMs = MOCK_LATENCY_MS } = {}) {
  await new Promise((resolve) => setTimeout(resolve, latencyMs));
  const url = new URL(path, 'http://mock');
  const method = options.method ?? 'GET';
  const body = options.body ? JSON.parse(options.body) : undefined;

  // Antes de responder, el simulador "vive" el tiempo que pasó desde la última petición.
  const now = new Date();
  advanceLive(state, now);
  expireFinishedIrrigation(state, now);
  for (const [routeMethod, pattern, handler] of routes) {
    const match = url.pathname.match(pattern);
    if (routeMethod === method && match) {
      return structuredClone(handler({ params: match.slice(1), query: url.searchParams, body }));
    }
  }
  throw new ApiError(404, `ruta simulada no encontrada ${method} ${url.pathname}`);
}

function fail(status, detail) {
  throw new ApiError(status, detail);
}

/**
 * `limit` de un historial, con el mismo rango que la API: fuera de 1 a 100 responde 422.
 *
 * @param {URLSearchParams} query
 * @returns {number}
 */
function listLimit(query) {
  const limit = Number(query.get('limit') ?? LIST_LIMIT_DEFAULT);
  if (!Number.isInteger(limit) || limit < 1 || limit > LIST_LIMIT_MAX) {
    fail(422, `limit debe estar entre 1 y ${LIST_LIMIT_MAX}`);
  }
  return limit;
}

function findDevice(nodeId) {
  return state.devices.find((device) => device.node_id === nodeId) ?? fail(404, 'Nodo no existe');
}

/**
 * Acepta cualquier correo y contraseña. Si el correo es de un usuario simulado entra con su
 * rol (así se prueban los dos tipos de usuario); si no, como administrador agrícola.
 */
function login({ body }) {
  if (!body?.email || !body?.password) fail(401, 'Credenciales inválidas');
  const known = state.users.find((user) => user.email === body.email.toLowerCase());
  const { id, name, email, role } = known ?? { ...state.users[0], email: body.email };
  return { access_token: 'token-simulado', token_type: 'bearer', user: { id, name, email, role } };
}

/** El simulador acepta cualquier contraseña: solo revisa lo mismo que la API en la nueva. */
function changePassword({ body }) {
  if (!body?.new_password || body.new_password.length < 8) fail(422, 'Contraseña muy corta');
  if (body.new_password === body.current_password) {
    fail(400, 'La contraseña nueva debe ser distinta de la actual');
  }
  const { id, name, email, role } = state.users[0];
  return { id, name, email, role, status: 'active' };
}

/** Con `farm_id`, solo los nodos de esa finca, como la API. */
function listDevices({ query }) {
  const farmId = query.get('farm_id');
  const devices = farmId
    ? state.devices.filter((device) => device.farm_id === farmId)
    : state.devices;
  return devices.map((device) => ({
    ...device,
    valve_open: state.irrigationSettings[device.node_id].active_command !== null,
  }));
}

function getHistory({ query }) {
  const variable = query.get('variable');
  const nodeId = query.get('node_id');
  const from = new Date(query.get('from'));
  const to = new Date(query.get('to'));
  if (from > to) fail(400, 'La fecha inicial es posterior a la final');

  if (variable === 'soil_ph') {
    const points = state.manualReadings
      .filter((reading) => reading.node_id === nodeId)
      .filter((reading) => new Date(reading.measured_at) >= from)
      .filter((reading) => new Date(reading.measured_at) <= to)
      .map((reading) => ({
        ts: reading.measured_at,
        avg: reading.value,
        min: reading.value,
        max: reading.value,
      }))
      .sort((a, b) => a.ts.localeCompare(b.ts));
    return {
      node_id: nodeId,
      variable,
      unit: 'pH',
      interval: 'manual',
      points,
      summary: summarize(points),
    };
  }

  const known = getVariable(variable) ?? fail(400, `Variable desconocida: ${variable}`);
  // La API da la luz como fracción de lecturas con luz; la web la muestra en %.
  const unit = variable === LIGHT_KEY ? 'fracción' : known.unit;
  findDevice(nodeId);
  const { interval, points } = buildNodeHistory(state, nodeId, variable, from, to, new Date());
  return { node_id: nodeId, variable, unit, interval, points, summary: summarize(points) };
}

function getRecentReadings({ query }) {
  const nodeId = query.get('node_id') ?? fail(400, 'Falta node_id');
  findDevice(nodeId);
  const limit = Number(query.get('limit') ?? RECENT_LIMIT_DEFAULT);
  if (!Number.isInteger(limit) || limit < 1 || limit > RECENT_LIMIT_MAX) {
    fail(422, `limit debe estar entre 1 y ${RECENT_LIMIT_MAX}`);
  }
  return recentReadings(state, nodeId, { limit, after: query.get('after') });
}

function listManualReadings({ query }) {
  const limit = Number(query.get('limit') ?? 10);
  return [...state.manualReadings]
    .sort((a, b) => b.measured_at.localeCompare(a.measured_at))
    .slice(0, limit);
}

// Calibración de fábrica del firmware (`include/defaults.h`) y separación mínima (ADR 0015).
const FACTORY_CALIBRATION = { dry_adc: 4095, wet_adc: 1639, source: 'firmware', updated_at: null };
const MIN_CALIBRATION_SPAN_ADC = 500;

/** Como la API: la calibración del nodo, o la de fábrica si nunca se cambió. */
function getSoilCalibration({ query }) {
  const device = findDevice(query.get('node_id') ?? fail(400, 'Falta node_id'));
  state.soilCalibrations ??= {};
  const saved = state.soilCalibrations[device.node_id] ?? FACTORY_CALIBRATION;
  return { node_id: device.node_id, farm_id: 'finca-uts', ...saved };
}

function setSoilCalibration({ query, body }) {
  if (body.dry_adc - body.wet_adc < MIN_CALIBRATION_SPAN_ADC) {
    fail(422, `El ADC seco debe superar al mojado en por lo menos ${MIN_CALIBRATION_SPAN_ADC}`);
  }
  const device = findDevice(query.get('node_id') ?? fail(400, 'Falta node_id'));
  state.soilCalibrations ??= {};
  state.soilCalibrations[device.node_id] = {
    dry_adc: body.dry_adc,
    wet_adc: body.wet_adc,
    source: 'manual',
    updated_at: new Date().toISOString(),
  };
  return getSoilCalibration({ query });
}

function resetSoilCalibration({ query }) {
  delete state.soilCalibrations?.[query.get('node_id')];
  return getSoilCalibration({ query });
}

function createManualReading({ body }) {
  findDevice(body.node_id);
  if (typeof body.value !== 'number' || body.value < PH_MIN || body.value > PH_MAX) {
    fail(422, `El pH debe estar entre ${PH_MIN} y ${PH_MAX}`);
  }
  if (new Date(body.measured_at) > new Date()) fail(422, 'La fecha no puede ser futura');
  if ((body.notes ?? '').length > NOTES_MAX_LENGTH) fail(422, 'Las notas son muy largas');

  const reading = {
    id: Math.max(0, ...state.manualReadings.map((item) => item.id)) + 1,
    node_id: body.node_id,
    variable: 'soil_ph',
    value: body.value,
    measured_at: body.measured_at,
    notes: body.notes || null,
    created_by: MOCK_USER_NAME,
  };
  state.manualReadings.push(reading);
  return reading;
}

function getIrrigationStatus({ params: [nodeId] }) {
  const device = findDevice(nodeId);
  const settings = state.irrigationSettings[nodeId];
  const active = settings.active_command;
  return {
    node_id: nodeId,
    online: device.online,
    valve_open: active !== null,
    ...settings,
    // Litros que lleva el riego en curso (caudalímetro de ejemplo hasta instalarlo).
    active_command: active && { ...active, water_volume_l: activeWaterL(active, new Date()) },
  };
}

function sendCommand({ params: [nodeId], body }) {
  const device = findDevice(nodeId);
  const settings = state.irrigationSettings[nodeId];
  if (!device.online) fail(409, 'El nodo está desconectado');
  if (body.action === 'start') {
    const valid = Number.isInteger(body.duration_s) && body.duration_s >= 1;
    if (!valid || body.duration_s > settings.max_duration_s) {
      fail(422, `duration_s debe estar entre 1 y ${settings.max_duration_s}`);
    }
    if (settings.active_command) fail(409, 'La válvula ya está abierta');
    const order = { durationS: body.duration_s, origin: 'manual', requestedBy: MOCK_USER_NAME };
    return startIrrigation(state, nodeId, order, new Date());
  }
  return stopIrrigation(state, nodeId, MOCK_USER_NAME, new Date());
}

function updateSettings({ params: [nodeId], body }) {
  findDevice(nodeId);
  state.irrigationSettings[nodeId].automatic_mode = Boolean(body.automatic_mode);
  return { automatic_mode: state.irrigationSettings[nodeId].automatic_mode };
}

function listCommands({ query }) {
  const nodeId = query.get('node_id');
  const limit = listLimit(query);
  return state.commands.filter((item) => !nodeId || item.node_id === nodeId).slice(0, limit);
}

const STATUS_ORDER = { new: 0, seen: 1, resolved: 2 };
const SEVERITY_ORDER = { critical: 0, warning: 1, info: 2 };
const ALLOWED_TRANSITIONS = { new: ['seen', 'resolved'], seen: ['resolved'], resolved: [] };

function listAlerts({ query }) {
  const statuses = query.get('status')?.split(',');
  return state.alerts
    .filter((alert) => !statuses || statuses.includes(alert.status))
    .sort(
      (a, b) =>
        STATUS_ORDER[a.status] - STATUS_ORDER[b.status] ||
        SEVERITY_ORDER[a.severity] - SEVERITY_ORDER[b.severity] ||
        b.created_at.localeCompare(a.created_at),
    );
}

/** Como la API: guarda solo la primera vez que se mostró cada alerta y responde 204. */
function markAlertsDisplayed({ body }) {
  const now = new Date().toISOString();
  for (const alert of state.alerts) {
    if (body.alert_ids.includes(alert.id) && !alert.displayed_at) alert.displayed_at = now;
  }
  return null;
}

/** Como la API: solo las alertas del modelo (`anomaly`) aceptan «¿Fue correcta?». */
function answerAlertFeedback({ params: [alertId], body }) {
  const alert =
    state.alerts.find((item) => item.id === Number(alertId)) ?? fail(404, 'Alerta no existe');
  if (alert.kind !== 'anomaly') fail(409, 'Solo las alertas del modelo se responden');
  alert.feedback = body.correct;
  alert.feedback_at = new Date().toISOString();
  return alert;
}

function updateAlert({ params: [alertId], body }) {
  const alert =
    state.alerts.find((item) => item.id === Number(alertId)) ?? fail(404, 'Alerta no existe');
  if (!ALLOWED_TRANSITIONS[alert.status].includes(body.status)) {
    fail(409, `No se puede pasar de ${alert.status} a ${body.status}`);
  }
  alert.status = body.status;
  alert.updated_at = new Date().toISOString();
  return alert;
}
