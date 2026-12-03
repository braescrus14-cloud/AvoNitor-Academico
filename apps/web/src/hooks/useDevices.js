import { useQuery } from '@tanstack/react-query';

import { apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';
import { LIVE_REFRESH_MS } from '@/lib/live';

import { useCurrentFarm } from './useCurrentFarm';

/**
 * Nodos de la finca que se ve, con su estado y última lectura (`GET /devices?farm_id=`). Lo
 * usan el marco de la app, el panel, el histórico, el riego, la finca y el registro de pH;
 * vive aquí para no duplicarlo. Se consulta al ritmo en vivo: todas las pantallas comparten
 * la misma caché.
 *
 * @param {{ refetchInterval?: number | false, allFarms?: boolean }} [options] `allFarms`
 *   pide los nodos de todas las fincas que ve el usuario (Sistema › Fincas y nodos).
 */
export function useDevices({ refetchInterval = LIVE_REFRESH_MS, allFarms = false } = {}) {
  const { farm, isReady } = useCurrentFarm();
  const farmId = allFarms ? undefined : farm?.id;
  return useQuery({
    queryKey: ['devices', allFarms ? 'all' : farmId],
    queryFn: () => apiFetch(withFarm('/devices', farmId)),
    enabled: allFarms || isReady,
    refetchInterval,
  });
}
