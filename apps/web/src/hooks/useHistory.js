import { useQueries, useQuery } from '@tanstack/react-query';

import { apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';

import { useCurrentFarm } from './useCurrentFarm';

const historyQuery = (farmId, { nodeId, variable, from, to }) => ({
  queryKey: ['telemetry', 'history', farmId, nodeId, variable, from, to],
  queryFn: () => {
    const params = new URLSearchParams({ node_id: nodeId, variable, from, to });
    return apiFetch(withFarm(`/telemetry/history?${params}`, farmId));
  },
  enabled: Boolean(nodeId && from && to),
});

/**
 * Serie agregada de una variable de un nodo (`GET /telemetry/history`).
 *
 * @param {{ nodeId?: string, variable: string, from: string, to: string }} params
 *   `from` y `to` en ISO 8601; la consulta espera hasta que haya un nodo elegido.
 */
export const useHistory = (params) => {
  const { farm } = useCurrentFarm();
  return useQuery(historyQuery(farm?.id, params));
};

/**
 * La misma variable de varios nodos, para compararlos. Comparte la caché con `useHistory`.
 *
 * @param {{ nodeIds: string[], variable: string, from?: string, to?: string }} params
 * @returns {{ isPending: boolean, isError: boolean, error: unknown, data: { nodeId: string, points: object[], summary: object }[] | undefined, refetch: () => void }}
 *   Con la forma que espera `QueryState`: `data` llega cuando están todas.
 */
export function useHistories({ nodeIds, variable, from, to }) {
  const { farm } = useCurrentFarm();
  return useQueries({
    queries: nodeIds.map((nodeId) => historyQuery(farm?.id, { nodeId, variable, from, to })),
    combine: (results) => {
      const failed = results.find((result) => result.isError);
      return {
        isPending: results.some((result) => result.isPending),
        isError: Boolean(failed),
        error: failed?.error,
        data: results.every((result) => result.isSuccess)
          ? results.map((result, index) => ({ nodeId: nodeIds[index], ...result.data }))
          : undefined,
        refetch: () => results.forEach((result) => result.refetch()),
      };
    },
  });
}
