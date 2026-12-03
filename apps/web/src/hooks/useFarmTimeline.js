import { useQueries, useQuery } from '@tanstack/react-query';

import { buildActivity } from '@/lib/activity';
import { apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';
import { LIST_LIMIT_MAX } from '@/lib/api/limits';
import { gapOf, getRange } from '@/lib/timeline';

import { useAlerts } from './useAlerts';
import { useAnalysisRuns } from './useAnalysisRuns';
import { useCommands } from './useCommands';
import { useCurrentFarm } from './useCurrentFarm';
import { useDevices } from './useDevices';
import { useNow } from './useNow';

/** Variables que reproduce la consola: el suelo (riego) y el aire (contexto). */
export const TIMELINE_VARIABLES = ['soil_moisture_pct', 'air_temperature_c', 'air_humidity_pct'];
/** Los puntos horarios basta con pedirlos de nuevo cada 5 min. */
const HISTORY_REFRESH_MS = 5 * 60_000;
/** Los de 5 min (ventanas de hasta 6 h) se piden cada minuto, para ver el último en vivo. */
const FINE_REFRESH_MS = 60_000;
/**
 * Órdenes y ejecuciones que se piden: el máximo que acepta la API. En 7 días con dos nodos
 * hay más análisis (cada 30 min) que esto, así que la vista de 7 días muestra los más
 * recientes. Pedir más daba 422 y la línea de tiempo quedaba sin eventos.
 */
const SOURCE_LIMIT = LIST_LIMIT_MAX;
const HOUR_MS = 3_600_000;
const ALL_ALERTS = [];

/**
 * `placeholderData` de una serie: mientras llega la ventana que avanzó (cada 5 min en 1 h y
 * 6 h, cada hora en 24 h) se sigue viendo la anterior, en vez de cambiar la sección por el
 * esqueleto y hacer saltar la página. Solo si es la misma finca, nodo, variable y largo de
 * ventana: al cambiar de rango o de finca no se muestra un dato que no corresponde.
 *
 * @param {unknown[]} queryKey La de `historyQuery`.
 * @returns {(previous: unknown, previousQuery?: { queryKey: unknown[] }) => unknown}
 */
export const keepSameSeries = (queryKey) => (previous, previousQuery) => {
  const before = previousQuery?.queryKey;
  if (!before) return undefined;
  const span = (key) => Date.parse(key[6]) - Date.parse(key[5]);
  const same = [2, 3, 4].every((index) => before[index] === queryKey[index]);
  return same && span(before) === span(queryKey) ? previous : undefined;
};

const historyQuery = (farmId, nodeId, variable, from, to, refreshMs) => {
  const queryKey = ['telemetry', 'history', farmId, nodeId, variable, from, to];
  return {
    queryKey,
    queryFn: () => {
      const params = new URLSearchParams({ node_id: nodeId, variable, from, to });
      return apiFetch(withFarm(`/telemetry/history?${params}`, farmId));
    },
    placeholderData: keepSameSeries(queryKey),
    staleTime: refreshMs,
    refetchInterval: refreshMs,
  };
};

/**
 * Todo lo que necesita la línea de tiempo de la consola para una ventana (24 h o 7 días, o
 * 1 h y 6 h en las gráficas de las páginas): la serie de cada nodo, la lluvia de cada hora, el registro de riegos, las alertas,
 * las ejecuciones del modelo y los eventos ya armados. Las consultas en vivo se comparten con el resto de la app.
 *
 * @param {string} rangeValue Clave de TREND_RANGES.
 * @returns {{
 *   from: number, to: number, gapMs: number,
 *   nodes: object[],
 *   series: Record<string, Record<string, { ts: string, avg: number }[]>>,
 *   weatherHours?: { hour: string, precipitation_mm: number | null }[],
 *   commands?: object[], alerts?: object[], runs?: object[],
 *   events: import('@/lib/activity').ActivityEvent[],
 *   isLoading: boolean,
 * }}
 */
export function useFarmTimeline(rangeValue) {
  const range = getRange(rangeValue);
  const now = useNow();
  // La clave de la consulta cambia con cada paso de los puntos (1 h o 5 min), no cada segundo:
  // así se aprovecha la caché. Con puntos horarios se pide una hora más para que la línea
  // llegue al borde izquierdo; con los de 5 min no, porque la API pasaría a puntos de 1 h.
  const fine = range.stepMs < HOUR_MS;
  const stepEnd = Math.ceil(now / range.stepMs) * range.stepMs;
  const fromIso = new Date(stepEnd - range.ms - (fine ? 0 : HOUR_MS)).toISOString();
  const toIso = new Date(stepEnd).toISOString();
  const refreshMs = fine ? FINE_REFRESH_MS : HISTORY_REFRESH_MS;

  const { farm } = useCurrentFarm();
  const devices = useDevices();
  const nodes = devices.data ?? [];
  const histories = useQueries({
    queries: nodes.flatMap((node) =>
      TIMELINE_VARIABLES.map((variable) =>
        historyQuery(farm?.id, node.node_id, variable, fromIso, toIso, refreshMs),
      ),
    ),
  });
  // Si falla, el mapa se ve sin lluvia: no es motivo para tapar la consola con un error.
  const weather = useQuery({
    queryKey: ['weather', 'hours', farm?.id, fromIso, toIso],
    queryFn: () =>
      apiFetch(
        withFarm(`/weather/hours?${new URLSearchParams({ from: fromIso, to: toIso })}`, farm?.id),
      ),
    enabled: Boolean(farm),
    staleTime: HISTORY_REFRESH_MS,
    refetchInterval: HISTORY_REFRESH_MS,
  });
  const commands = useCommands(SOURCE_LIMIT);
  const alerts = useAlerts(ALL_ALERTS);
  const runs = useAnalysisRuns(undefined, { limit: SOURCE_LIMIT });

  const series = Object.fromEntries(
    nodes.map((node, nodeIndex) => [
      node.node_id,
      Object.fromEntries(
        TIMELINE_VARIABLES.map((variable, variableIndex) => [
          variable,
          histories[nodeIndex * TIMELINE_VARIABLES.length + variableIndex]?.data?.points ?? [],
        ]),
      ),
    ]),
  );
  const from = now - range.ms;
  const nodeNames = Object.fromEntries(nodes.map((node) => [node.node_id, node.name]));
  const events = buildActivity({
    alerts: alerts.data,
    commands: commands.data,
    runs: runs.data,
    nodeNames,
    limit: Infinity,
  }).filter((event) => Date.parse(event.at) >= from);

  return {
    from,
    to: now,
    gapMs: gapOf(range),
    nodes,
    series,
    weatherHours: weather.data?.hours,
    commands: commands.data,
    alerts: alerts.data,
    runs: runs.data,
    events,
    // `isPending` y no `isLoading`: mientras no se sabe la finca la consulta aún no corre.
    isLoading: devices.isPending || histories.some((query) => query.isLoading),
  };
}
