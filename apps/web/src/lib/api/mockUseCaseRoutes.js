/**
 * Rutas simuladas de los casos de uso sin backend todavía: análisis del modelo (predicciones
 * y recomendaciones), reportes, usuarios y monitoreo del sistema. Las usa mockServer.js;
 * la forma de cada respuesta está en docs/diseno/datos-api.md.
 */
import { MIN_PASSWORD_CHARS } from '@/lib/passwords';
import { SENSOR_VARIABLES } from '@/lib/variables';

import { buildSensorHistory, summarize } from './mockData';
import { EXPECTED_READINGS_PER_HOUR, linkQuality, nextAnalysisAt, runAnalysis } from './mockLive';

const REPORT_MAX_DAYS = 90;
const DAY_MS = 24 * 3_600_000;

/**
 * @param {{
 *   getState: () => object,
 *   fail: (status: number, detail: string) => never,
 *   listLimit: (query: URLSearchParams) => number,
 * }} helpers
 * @returns {[string, RegExp, (request: object) => unknown][]}
 */
export function createUseCaseRoutes({ getState, fail, listLimit }) {
  const inRange = (iso, from, to) => new Date(iso) >= from && new Date(iso) <= to;
  const nodeName = (nodeId) =>
    getState().devices.find((device) => device.node_id === nodeId)?.name ?? nodeId;

  function latestRecommendations() {
    const latest = new Map();
    for (const run of getState().analysisRuns) {
      const current = latest.get(run.node_id);
      if (!current || run.created_at > current.created_at) latest.set(run.node_id, run);
    }
    return [...latest.values()];
  }

  function listAnalysisRuns({ query }) {
    const nodeId = query.get('node_id');
    const limit = listLimit(query);
    return getState()
      .analysisRuns.filter((run) => !nodeId || run.node_id === nodeId)
      .sort((a, b) => b.created_at.localeCompare(a.created_at))
      .slice(0, limit);
  }

  function startAnalysis() {
    const state = getState();
    if (!state.devices.some((device) => device.online)) {
      fail(409, 'No hay nodos en línea para analizar');
    }
    return runAnalysis(state, 'manual', new Date());
  }

  function buildReportSummary(report) {
    const state = getState();
    const from = new Date(report.from);
    const to = new Date(report.to);
    const commands = state.commands.filter(
      (item) => report.node_ids.includes(item.node_id) && inRange(item.issued_at, from, to),
    );
    const runs = state.analysisRuns.filter(
      (run) => report.node_ids.includes(run.node_id) && inRange(run.created_at, from, to),
    );
    return {
      nodes: report.node_ids.map((nodeId) => ({
        node_id: nodeId,
        name: nodeName(nodeId),
        variables: Object.fromEntries(
          SENSOR_VARIABLES.map((variable) => [
            variable.key,
            summarize(buildSensorHistory(variable.key, from, to).points),
          ]),
        ),
      })),
      irrigation: {
        count: commands.filter((item) => item.action === 'start').length,
        completed: commands.filter((item) => item.status === 'completed').length,
        water_l: Math.round(commands.reduce((sum, item) => sum + (item.water_volume_l ?? 0), 0)),
      },
      analysis: {
        runs: runs.length,
        recommended: runs.filter((run) => run.irrigation_recommended).length,
      },
      alerts: state.alerts.filter((alert) => inRange(alert.created_at, from, to)).length,
    };
  }

  function getReport({ params: [reportId] }) {
    const report =
      getState().reports.find((item) => item.id === reportId) ?? fail(404, 'Reporte no existe');
    return { ...report, summary: buildReportSummary(report) };
  }

  function createReport({ body }) {
    const from = new Date(body.from);
    const to = new Date(body.to);
    if (!(from < to)) fail(422, 'La fecha inicial debe ser anterior a la final');
    if (to - from > REPORT_MAX_DAYS * DAY_MS) fail(422, `Máximo ${REPORT_MAX_DAYS} días`);
    if (!body.node_ids?.length) fail(422, 'Elija al menos un nodo');
    const state = getState();
    const report = {
      id: `r-${String(state.reports.length + 13).padStart(4, '0')}`,
      title: body.title || 'Reporte de monitoreo',
      from: from.toISOString(),
      to: to.toISOString(),
      node_ids: body.node_ids,
      created_at: new Date().toISOString(),
      created_by: 'Ana Pérez',
      status: 'ready',
    };
    state.reports.unshift(report);
    return report;
  }

  function createUser({ body }) {
    const state = getState();
    if (!body.name?.trim() || !body.email?.includes('@'))
      fail(422, 'Nombre y correo son obligatorios');
    // Como la API (P-27): el administrador fija una contraseña temporal que no se guarda aquí.
    if ((body.password?.length ?? 0) < MIN_PASSWORD_CHARS)
      fail(422, `La contraseña temporal debe tener al menos ${MIN_PASSWORD_CHARS} caracteres`);
    // Los correos se comparan normalizados: «ANA@x.co» es la misma cuenta que «ana@x.co».
    const email = body.email.trim().toLowerCase();
    if (state.users.some((user) => user.email === email)) fail(409, 'Ese correo ya existe');
    // Como la API (P-29): un agricultor sale con sus fincas; a un admin o a un técnico no se le
    // asignan.
    const role = ['admin', 'technician'].includes(body.role) ? body.role : 'farmer';
    const farmIds = [...new Set(body.farm_ids ?? [])];
    if (role === 'farmer' && farmIds.length === 0)
      fail(422, 'Un agricultor necesita al menos una finca');
    if (role !== 'farmer' && farmIds.length > 0) fail(422, 'Ve todas las fincas: no se le asignan');
    const unknown = farmIds.find((farmId) => !state.farms.some((farm) => farm.id === farmId));
    if (unknown) fail(400, `No existe la finca '${unknown}'`);
    const user = {
      id: Math.max(...state.users.map((item) => item.id)) + 1,
      name: body.name.trim(),
      email,
      role,
      farm_ids: farmIds,
      status: 'invited',
      last_login_at: null,
    };
    state.users.push(user);
    return user;
  }

  // Como `PUT /users/{id}/farms` (P-29): reemplaza las fincas de un agricultor.
  function setUserFarms({ params: [userId], body }) {
    const state = getState();
    const user = state.users.find((item) => item.id === Number(userId)) ?? fail(404, 'No existe');
    const farmIds = [...new Set(body.farm_ids ?? [])];
    if (farmIds.length === 0) fail(422, 'Fincas: debe tener al menos 1 elemento');
    if (user.role !== 'farmer') fail(409, 'Ve todas las fincas: no se le asignan');
    const unknown = farmIds.find((farmId) => !state.farms.some((farm) => farm.id === farmId));
    if (unknown) fail(400, `No existe la finca '${unknown}'`);
    user.farm_ids = farmIds.sort();
    return user;
  }

  function deleteUser({ params: [userId] }) {
    const state = getState();
    const user = state.users.find((item) => item.id === Number(userId)) ?? fail(404, 'No existe');
    if (user.role === 'admin' && state.users.filter((item) => item.role === 'admin').length === 1) {
      fail(409, 'No se puede eliminar al único administrador del sistema');
    }
    state.users = state.users.filter((item) => item.id !== user.id);
    return null;
  }

  function sensorHealth() {
    const now = new Date();
    return getState().devices.map((device) => {
      const reading = device.latest_reading ?? {};
      const quality = linkQuality(getState(), device.node_id, now);
      const status = (value) => (!device.online ? 'offline' : value == null ? 'no_data' : 'ok');
      return {
        node_id: device.node_id,
        name: device.name,
        online: device.online,
        last_seen_at: device.last_seen_at,
        readings_last_hour: quality.readings_last_hour,
        expected_readings_per_hour: EXPECTED_READINGS_PER_HOUR,
        packet_loss_pct: device.online ? quality.packet_loss_pct : null,
        rssi_dbm: device.rssi_dbm,
        sensors: [
          {
            key: 'soil_1',
            label: 'Humedad del suelo 1',
            model: 'Capacitivo',
            value: reading.sensors?.soil_moisture_1_pct,
            unit: '%',
          },
          {
            key: 'soil_2',
            label: 'Humedad del suelo 2',
            model: 'Capacitivo',
            value: reading.sensors?.soil_moisture_2_pct,
            unit: '%',
          },
          {
            key: 'dht22',
            label: 'Temperatura y humedad',
            model: 'DHT22',
            value: reading.air_temperature_c,
            unit: '°C',
          },
          // El LDR solo dice si hay luz: como en la API, sin valor ni unidad (datos-api.md).
          { key: 'ldr', label: 'Luz', model: 'LDR', value: null, unit: null },
        ].map((sensor) => ({
          ...sensor,
          status: status(sensor.key === 'ldr' ? reading.light_detected : sensor.value),
        })),
        actuators: [
          { key: 'relay', label: 'Relé de la válvula', status: device.online ? 'ok' : 'offline' },
          { key: 'flow', label: 'Caudalímetro', status: 'planned' },
        ],
      };
    });
  }

  function checkWeatherService() {
    const service = getState().weatherService;
    const check = { at: new Date().toISOString(), status: 'ok', latency_ms: 210, detail: null };
    service.checks.unshift(check);
    service.last_success_at = check.at;
    service.status = 'ok';
    return service;
  }

  return [
    ['GET', /^\/irrigation\/recommendations\/latest$/, latestRecommendations],
    ['GET', /^\/analysis\/runs$/, listAnalysisRuns],
    ['POST', /^\/analysis\/runs$/, startAnalysis],
    [
      'GET',
      /^\/analysis\/model$/,
      () => ({ ...getState().model, next_run_at: nextAnalysisAt(getState()) }),
    ],
    ['GET', /^\/reports$/, () => getState().reports],
    ['POST', /^\/reports$/, createReport],
    ['GET', /^\/reports\/([\w-]+)$/, getReport],
    ['GET', /^\/users$/, () => getState().users],
    ['POST', /^\/users$/, createUser],
    ['PUT', /^\/users\/(\d+)\/farms$/, setUserFarms],
    ['DELETE', /^\/users\/(\d+)$/, deleteUser],
    ['GET', /^\/system\/sensors$/, sensorHealth],
    ['GET', /^\/system\/weather-service$/, () => getState().weatherService],
    ['POST', /^\/system\/weather-service\/check$/, checkWeatherService],
  ];
}
