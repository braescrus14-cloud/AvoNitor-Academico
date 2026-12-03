import { useQuery } from '@tanstack/react-query';

import { apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';
import { LIVE_REFRESH_MS } from '@/lib/live';

import { useCurrentFarm } from './useCurrentFarm';

/**
 * Alertas filtradas por estado (`GET /alerts?status=...`), ya ordenadas por la API. La usan
 * el marco de la app (contador y avisos de alertas nuevas), el panel y la pantalla de
 * alertas. Se consulta al ritmo en vivo para cumplir la latencia de alertas del FDC.
 *
 * @param {string[]} [statuses] Estados a incluir (`new`, `seen`, `resolved`); vacío = todas.
 * @param {{ refetchInterval?: number | false, allFarms?: boolean }} [options] `allFarms`: las de
 *   todas las fincas del usuario, para los avisos.
 */
export const useAlerts = (
  statuses = [],
  { refetchInterval = LIVE_REFRESH_MS, allFarms = false } = {},
) => {
  const { farm, isReady } = useCurrentFarm();
  const farmId = allFarms ? undefined : farm?.id;
  const query = statuses.length > 0 ? `?status=${statuses.join(',')}` : '';
  return useQuery({
    queryKey: ['alerts', farmId, statuses],
    queryFn: () => apiFetch(withFarm(`/alerts${query}`, farmId)),
    enabled: isReady,
    refetchInterval,
  });
};
