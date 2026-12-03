import { useQuery } from '@tanstack/react-query';

import { apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';

import { useCurrentFarm } from './useCurrentFarm';

/**
 * Clima de la finca (`GET /weather/today`): la lluvia que cayó en las últimas 24 h y la
 * probabilidad de lluvia de las próximas 12 h (`datos-api.md`). Lo usan el panel y el análisis.
 */
export function useWeatherToday() {
  const { farm } = useCurrentFarm();
  return useQuery({
    queryKey: ['weather', 'today', farm?.id],
    queryFn: () => apiFetch(withFarm('/weather/today', farm?.id)),
    // Sin finca no hay clima que pedir (la API respondería 404).
    enabled: Boolean(farm),
  });
}
