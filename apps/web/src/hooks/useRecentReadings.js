import { useQuery, useQueryClient } from '@tanstack/react-query';

import { apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';
import { LIVE_REFRESH_MS, SPARKLINE_READINGS, mergeRecentReadings } from '@/lib/live';

import { useCurrentFarm } from './useCurrentFarm';

/**
 * Últimas lecturas de un nodo (`GET /telemetry/recent`) para las gráficas en vivo. La
 * primera consulta trae la ventana completa; las siguientes piden solo lo nuevo (`after`) y
 * lo suman a la caché, así cada 5 s viajan unos pocos bytes y no la ventana entera.
 *
 * @param {string | undefined} nodeId
 * @param {{ limit?: number }} [options] Lecturas que se conservan.
 */
export function useRecentReadings(nodeId, { limit = SPARKLINE_READINGS } = {}) {
  const queryClient = useQueryClient();
  const { farm } = useCurrentFarm();
  const queryKey = ['telemetry', 'recent', farm?.id, nodeId, limit];
  return useQuery({
    queryKey,
    queryFn: async () => {
      const previous = queryClient.getQueryData(queryKey);
      const params = new URLSearchParams({ node_id: nodeId, limit: String(limit) });
      const lastTs = previous?.readings.at(-1)?.ts;
      if (lastTs) params.set('after', lastTs);
      const path = withFarm(`/telemetry/recent?${params}`, farm?.id);
      return mergeRecentReadings(previous, await apiFetch(path), limit);
    },
    enabled: Boolean(nodeId),
    refetchInterval: LIVE_REFRESH_MS,
  });
}
