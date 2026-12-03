import { useQuery } from '@tanstack/react-query';

import { apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';
import { LIVE_REFRESH_MS } from '@/lib/live';

import { useCurrentFarm } from './useCurrentFarm';

/**
 * Últimas órdenes de riego de todos los nodos (`GET /irrigation/commands` sin `node_id`).
 * Las usan la línea de tiempo (cuándo corrió el agua) y los registros de la consola.
 *
 * @param {number} [limit=10]
 */
export function useCommands(limit = 10) {
  const { farm, isReady } = useCurrentFarm();
  return useQuery({
    queryKey: ['irrigation', 'commands', 'all', farm?.id, limit],
    queryFn: () => apiFetch(withFarm(`/irrigation/commands?limit=${limit}`, farm?.id)),
    enabled: isReady,
    refetchInterval: LIVE_REFRESH_MS,
  });
}
