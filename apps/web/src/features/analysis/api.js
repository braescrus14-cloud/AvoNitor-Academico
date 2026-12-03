import { useMutation, useQueryClient } from '@tanstack/react-query';

import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';

/**
 * Ejecuta el modelo ahora para los nodos en línea (`POST /analysis/runs`). Refresca el
 * historial, la última recomendación y el riego (en modo automático el core puede abrir la
 * válvula con el resultado) y las alertas que eso genere.
 */
export const useStartAnalysis = () => {
  const queryClient = useQueryClient();
  const { farm } = useCurrentFarm();
  return useMutation({
    mutationFn: () => apiFetch(withFarm('/analysis/runs', farm?.id), { method: 'POST' }),
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['analysis'] }),
        queryClient.invalidateQueries({ queryKey: ['irrigation'] }),
        queryClient.invalidateQueries({ queryKey: ['devices'] }),
        queryClient.invalidateQueries({ queryKey: ['alerts'] }),
      ]),
  });
};
