import { useQuery } from '@tanstack/react-query';

import { apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';
import { LIVE_REFRESH_MS } from '@/lib/live';

import { useCurrentFarm } from './useCurrentFarm';

/**
 * Última recomendación del modelo de riego por nodo
 * (`GET /irrigation/recommendations/latest`). La usan el panel, el riego y el análisis.
 *
 * @param {{ refetchInterval?: number | false }} [options]
 */
export function useLatestRecommendations({ refetchInterval = LIVE_REFRESH_MS } = {}) {
  const { farm, isReady } = useCurrentFarm();
  return useQuery({
    queryKey: ['irrigation', 'recommendations', 'latest', farm?.id],
    queryFn: () => apiFetch(withFarm('/irrigation/recommendations/latest', farm?.id)),
    enabled: isReady,
    refetchInterval,
  });
}
