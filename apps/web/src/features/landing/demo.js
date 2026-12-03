/**
 * Datos de la demostración de la presentación. Quien la visita no tiene sesión, así que no
 * puede leer la API real: la página corre el mismo simulador del modo demostración
 * (`lib/api/mockServer.js`, que responde las rutas de docs/diseno/datos-api.md) y lo pinta
 * con los mismos componentes y funciones de la consola. El simulador se descarga aparte, al
 * abrir la página, y sus consultas van bajo la clave `demo` para no mezclarse con las reales.
 */
import { useQueries, useQuery } from '@tanstack/react-query';

import { useConsole } from '@/hooks/useConsole';
import { TIMELINE_VARIABLES } from '@/hooks/useFarmTimeline';
import { useNow } from '@/hooks/useNow';
import { buildActivity } from '@/lib/activity';
import { LIVE_REFRESH_MS, SPARKLINE_READINGS } from '@/lib/live';
import { getRange, nodeSnapshots } from '@/lib/timeline';
import { HISTORY_VARIABLES } from '@/lib/variables';

/** Los puntos del histórico son horarios: basta con pedirlos de nuevo cada 5 min. */
const HISTORY_REFRESH_MS = 5 * 60_000;
/** Órdenes y ejecuciones que caben en 7 días, como en la consola. */
const SOURCE_LIMIT = 400;
const HOUR_MS = 3_600_000;
/** Ventana de «Qué mide»: un día para los sensores; el pH se anota pocas veces al mes. */
const SENSOR_WINDOW_MS = 24 * HOUR_MS;
const MANUAL_WINDOW_MS = 30 * 24 * HOUR_MS;

let simulator;

/**
 * Responde una ruta de la API con el simulador, sin retardo.
 *
 * @param {string} path Ruta relativa a `/api/v1`, p. ej. `/devices`.
 * @returns {Promise<any>}
 */
export function demoFetch(path) {
  simulator ??= import('@/lib/api/mockServer');
  return simulator.then(({ mockFetch }) => mockFetch(path, {}, { latencyMs: 0 }));
}

const demoQuery = (key, path, refetchInterval = LIVE_REFRESH_MS) => ({
  queryKey: ['demo', ...key],
  queryFn: () => demoFetch(path),
  refetchInterval,
});

/**
 * Lo que la demostración muestra en vivo: nodos, sus últimas lecturas (para las mini
 * gráficas) y la última recomendación del modelo. Se actualiza cada 5 s, como la app.
 *
 * @returns {{
 *   devices: object[],
 *   readings: Record<string, object[]>,
 *   recommendations: object[],
 *   updatedAt: number,
 *   isError: boolean,
 * }}
 */
export function useDemoLive() {
  const devicesQuery = useQuery(demoQuery(['devices'], '/devices'));
  const devices = devicesQuery.data ?? [];
  const recent = useQueries({
    queries: devices.map((device) =>
      demoQuery(
        ['recent', device.node_id],
        `/telemetry/recent?node_id=${device.node_id}&limit=${SPARKLINE_READINGS}`,
      ),
    ),
  });
  const recommendations = useQuery(
    demoQuery(['recommendations'], '/irrigation/recommendations/latest'),
  );

  return {
    devices,
    readings: Object.fromEntries(
      devices.map((device, index) => [device.node_id, recent[index]?.data?.readings ?? []]),
    ),
    recommendations: recommendations.data ?? [],
    updatedAt: devicesQuery.dataUpdatedAt,
    isError: devicesQuery.isError,
  };
}

/**
 * La ventana de la línea de tiempo de la demostración (24 h o 7 días), armada igual que
 * `useFarmTimeline`: series horarias por nodo, riegos, alertas, análisis, eventos y el
 * estado de cada nodo en el instante que se mira.
 *
 * @param {object[]} devices Nodos de `useDemoLive`.
 */
export function useDemoTimeline(devices) {
  const { timeline } = useConsole();
  const range = getRange(timeline.range);
  const now = useNow();
  // La clave cambia cada hora, no cada segundo, para aprovechar la caché.
  const hourEnd = Math.ceil(now / HOUR_MS) * HOUR_MS;
  const fromIso = new Date(hourEnd - range.ms - HOUR_MS).toISOString();
  const toIso = new Date(hourEnd).toISOString();

  const histories = useQueries({
    queries: devices.flatMap((device) =>
      TIMELINE_VARIABLES.map((variable) => {
        const params = new URLSearchParams({
          node_id: device.node_id,
          variable,
          from: fromIso,
          to: toIso,
        });
        return demoQuery(
          ['history', device.node_id, variable, fromIso, toIso],
          `/telemetry/history?${params}`,
          HISTORY_REFRESH_MS,
        );
      }),
    ),
  });
  const commands = useQuery(
    demoQuery(['commands'], `/irrigation/commands?limit=${SOURCE_LIMIT}`),
  ).data;
  const alerts = useQuery(demoQuery(['alerts'], '/alerts')).data;
  const runs = useQuery(demoQuery(['runs'], `/analysis/runs?limit=${SOURCE_LIMIT}`)).data;

  const series = Object.fromEntries(
    devices.map((device, deviceIndex) => [
      device.node_id,
      Object.fromEntries(
        TIMELINE_VARIABLES.map((variable, variableIndex) => [
          variable,
          histories[deviceIndex * TIMELINE_VARIABLES.length + variableIndex]?.data?.points ?? [],
        ]),
      ),
    ]),
  );
  const from = now - range.ms;
  const nodeNames = Object.fromEntries(devices.map((device) => [device.node_id, device.name]));
  const events = buildActivity({ alerts, commands, runs, nodeNames, limit: Infinity }).filter(
    (event) => Date.parse(event.at) >= from,
  );

  return {
    from,
    to: now,
    nodes: devices,
    series,
    commands,
    alerts,
    events,
    snapshots: nodeSnapshots({
      devices,
      series,
      commands,
      at: timeline.at,
      live: timeline.live,
    }),
  };
}

/**
 * Historia de cada variable de `lib/variables.js` para la sección «Qué mide»: el último día
 * de cada sensor y el último mes de pH (registro manual), por nodo. La ventana termina al
 * cerrar la hora en curso, para que cada hora sea una columna entera.
 *
 * @param {object[]} devices Nodos de `useDemoLive`.
 * @returns {Record<string, {
 *   from: number,
 *   to: number,
 *   nodes: { nodeId: string, name: string, points: { ts: string, avg: number }[] }[],
 * }>} Por clave de variable.
 */
export function useDemoVariableHistory(devices) {
  const now = useNow();
  const hourEnd = Math.ceil(now / HOUR_MS) * HOUR_MS;
  const windows = HISTORY_VARIABLES.map((variable) => ({
    variable,
    from: hourEnd - (variable.manual ? MANUAL_WINDOW_MS : SENSOR_WINDOW_MS),
  }));

  const histories = useQueries({
    queries: devices.flatMap((device) =>
      windows.map(({ variable, from }) => {
        const params = new URLSearchParams({
          node_id: device.node_id,
          variable: variable.key,
          from: new Date(from).toISOString(),
          to: new Date(hourEnd).toISOString(),
        });
        return demoQuery(
          ['history', device.node_id, variable.key, from, hourEnd],
          `/telemetry/history?${params}`,
          HISTORY_REFRESH_MS,
        );
      }),
    ),
  });

  return Object.fromEntries(
    windows.map(({ variable, from }, variableIndex) => [
      variable.key,
      {
        from,
        to: hourEnd,
        nodes: devices.map((device, deviceIndex) => ({
          nodeId: device.node_id,
          name: device.name,
          points: histories[deviceIndex * windows.length + variableIndex]?.data?.points ?? [],
        })),
      },
    ]),
  );
}
