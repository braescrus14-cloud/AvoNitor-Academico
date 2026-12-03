import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { apiFetch } from '@/lib/api/client';

const featuresKey = (farmId) => ['farms', farmId, 'features'];

/**
 * Lo levantado en una finca (`GET /farms/{farm_id}/features`), cada elemento con su área, su
 * largo, los árboles de su hilera y sus advertencias.
 *
 * @param {string | undefined} farmId
 */
export const useFarmFeatures = (farmId) =>
  useQuery({
    queryKey: featuresKey(farmId),
    queryFn: () => apiFetch(`/farms/${farmId}/features`),
    enabled: Boolean(farmId),
  });

/**
 * Al guardar o borrar se vuelve a pedir la lista (las advertencias de los demás pueden
 * cambiar) y los lotes (el contorno de un lote cambia su área).
 */
function useFeatureMutation(request) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: request,
    onSuccess: (_result, { farmId }) => {
      queryClient.invalidateQueries({ queryKey: featuresKey(farmId) });
      queryClient.invalidateQueries({ queryKey: ['farms', farmId, 'plots'] });
    },
  });
}

/** Marca un elemento (`POST /farms/{farm_id}/features`, solo admin). Recibe `{ farmId, feature }`. */
export const useCreateFeature = () =>
  useFeatureMutation(({ farmId, feature }) =>
    apiFetch(`/farms/${farmId}/features`, { method: 'POST', body: JSON.stringify(feature) }),
  );

/**
 * Corrige un elemento (`PATCH /farms/{farm_id}/features/{id}`, solo admin). Recibe
 * `{ farmId, featureId, changes }`.
 */
export const useUpdateFeature = () =>
  useFeatureMutation(({ farmId, featureId, changes }) =>
    apiFetch(`/farms/${farmId}/features/${featureId}`, {
      method: 'PATCH',
      body: JSON.stringify(changes),
    }),
  );

/** Borra un elemento (`DELETE /farms/{farm_id}/features/{id}`). Recibe `{ farmId, featureId }`. */
export const useDeleteFeature = () =>
  useFeatureMutation(({ farmId, featureId }) =>
    apiFetch(`/farms/${farmId}/features/${featureId}`, { method: 'DELETE' }),
  );
