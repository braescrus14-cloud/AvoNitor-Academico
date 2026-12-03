import { useQuery } from '@tanstack/react-query';

import { apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';
import { LIVE_REFRESH_MS } from '@/lib/live';

import { useCurrentFarm } from './useCurrentFarm';

/**
 * Historial de ejecuciones del modelo de riego (`GET /analysis/runs`) de la finca que se ve:
 * cada una con su predicción, la recomendación y las variables que usó. Lo usan el análisis y
 * la actividad en vivo del panel.
 *
 * @param {string | undefined} nodeId Vacío = todos los nodos de la finca.
 * @param {{ limit?: number }} [options]
 */
export function useAnalysisRuns(nodeId, { limit = 20 } = {}) {
  const { farm, isReady } = useCurrentFarm();
  const path = `/analysis/runs?limit=${limit}${nodeId ? `&node_id=${encodeURIComponent(nodeId)}` : ''}`;
  return useQuery({
    queryKey: ['analysis', 'runs', farm?.id, nodeId ?? 'all', limit],
    queryFn: () => apiFetch(withFarm(path, farm?.id)),
    enabled: isReady,
    refetchInterval: LIVE_REFRESH_MS,
  });
}
