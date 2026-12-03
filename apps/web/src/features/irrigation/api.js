import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';
import { LIVE_REFRESH_MS } from '@/lib/live';

/**
 * Estado de riego de un nodo (`GET /irrigation/nodes/{node_id}`): válvula, orden activa (con
 * los litros que lleva) y modo automático. Se consulta al ritmo en vivo: en modo automático
 * la válvula puede abrirse en cualquier momento y con ella abierta corre el agua.
 *
 * @param {string | undefined} nodeId
 */
export const useIrrigationStatus = (nodeId) => {
  const { farm } = useCurrentFarm();
  return useQuery({
    queryKey: ['irrigation', 'status', farm?.id, nodeId],
    queryFn: () => apiFetch(withFarm(`/irrigation/nodes/${nodeId}`, farm?.id)),
    enabled: Boolean(nodeId),
    refetchInterval: LIVE_REFRESH_MS,
  });
};

/**
 * Historial de órdenes de riego de un nodo (`GET /irrigation/commands`).
 *
 * @param {string | undefined} nodeId
 */
export const useIrrigationCommands = (nodeId) => {
  const { farm } = useCurrentFarm();
  return useQuery({
    queryKey: ['irrigation', 'commands', farm?.id, nodeId],
    queryFn: () => apiFetch(withFarm(`/irrigation/commands?node_id=${nodeId}&limit=20`, farm?.id)),
    enabled: Boolean(nodeId),
    refetchInterval: LIVE_REFRESH_MS,
  });
};

/**
 * Riegos hechos a mano cerca de un nodo (`GET /irrigation/hand-waterings`), el más reciente
 * arriba.
 *
 * @param {string | undefined} nodeId
 */
export const useHandWaterings = (nodeId) => {
  const { farm } = useCurrentFarm();
  return useQuery({
    queryKey: ['irrigation', 'hand-waterings', farm?.id, nodeId],
    queryFn: () =>
      apiFetch(
        withFarm(
          `/irrigation/hand-waterings?node_id=${encodeURIComponent(nodeId)}&limit=20`,
          farm?.id,
        ),
      ),
    enabled: Boolean(nodeId),
  });
};

/**
 * Anota un riego hecho a mano (`POST /irrigation/hand-waterings`). Recibe el cuerpo de
 * `handWateringPayload`.
 */
export const useRecordHandWatering = () => {
  const { farm } = useCurrentFarm();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (watering) =>
      apiFetch(withFarm('/irrigation/hand-waterings', farm?.id), {
        method: 'POST',
        body: JSON.stringify(watering),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['irrigation', 'hand-waterings'] }),
  });
};

/**
 * Borra un riego a mano (`DELETE /irrigation/hand-waterings/{id}`): solo quien lo anotó o el
 * administrador (la API responde 403 a los demás).
 */
export const useDeleteHandWatering = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (wateringId) =>
      apiFetch(`/irrigation/hand-waterings/${wateringId}`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['irrigation', 'hand-waterings'] }),
  });
};

/** Tras una orden cambian el estado, el historial y la válvula que muestra el panel. */
function useInvalidateIrrigation() {
  const queryClient = useQueryClient();
  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: ['irrigation'] }),
      queryClient.invalidateQueries({ queryKey: ['devices'] }),
      queryClient.invalidateQueries({ queryKey: ['alerts'] }),
    ]);
}

/**
 * Envía una orden de encendido o apagado (`POST /irrigation/nodes/{node_id}/commands`).
 *
 * @param {string | undefined} nodeId
 * @returns Mutación que recibe `{ action: 'start', duration_s }` o `{ action: 'stop' }`.
 */
export const useSendIrrigationCommand = (nodeId) => {
  const { farm } = useCurrentFarm();
  const invalidate = useInvalidateIrrigation();
  return useMutation({
    mutationFn: (command) =>
      apiFetch(withFarm(`/irrigation/nodes/${nodeId}/commands`, farm?.id), {
        method: 'POST',
        body: JSON.stringify(command),
      }),
    onSuccess: invalidate,
  });
};

/**
 * Activa o desactiva el modo automático (`PATCH /irrigation/nodes/{node_id}/settings`).
 *
 * El cambio se ve al instante en el estado del nodo y se deshace si la API lo rechaza. Antes
 * la mutación seguía «pendiente» hasta recargar riego, nodos y alertas, y el interruptor se
 * quedaba bloqueado varios segundos aunque el cambio ya estuviera guardado.
 *
 * @param {string | undefined} nodeId
 */
export const useUpdateIrrigationSettings = (nodeId) => {
  const { farm } = useCurrentFarm();
  const queryClient = useQueryClient();
  const statusKey = ['irrigation', 'status', farm?.id, nodeId];
  return useMutation({
    mutationFn: (settings) =>
      apiFetch(withFarm(`/irrigation/nodes/${nodeId}/settings`, farm?.id), {
        method: 'PATCH',
        body: JSON.stringify(settings),
      }),
    onMutate: async (settings) => {
      // La clave se fija al mutar: si se elige otro nodo antes de que responda la API, los
      // callbacks reciben las opciones del render nuevo y escribirían en la caché del otro nodo.
      const key = statusKey;
      // Una consulta en vuelo traería el valor viejo y pisaría el cambio optimista.
      await queryClient.cancelQueries({ queryKey: key });
      const previous = queryClient.getQueryData(key);
      if (previous) queryClient.setQueryData(key, { ...previous, ...settings });
      return { key, previous };
    },
    onError: (_error, _settings, context) => {
      if (context?.previous) queryClient.setQueryData(context.key, context.previous);
    },
    onSuccess: (saved, _settings, context) => {
      queryClient.setQueryData(context.key, (current) => current && { ...current, ...saved });
    },
    // Sin `return`: la mutación termina con la respuesta y no espera a la recarga.
    onSettled: (_saved, _error, _settings, context) => {
      if (context) queryClient.invalidateQueries({ queryKey: context.key });
    },
  });
};

/**
 * Bombas de la finca que se ve, con el agua de su fuente (`GET /water/pumps`).
 */
export const usePumps = () => {
  const { farm, isReady } = useCurrentFarm();
  return useQuery({
    queryKey: ['water', 'pumps', farm?.id],
    queryFn: () => apiFetch(withFarm('/water/pumps', farm?.id)),
    enabled: isReady,
    refetchInterval: LIVE_REFRESH_MS,
  });
};

/**
 * Litros por día de una bomba (`GET /water/pumps/{id}/history`).
 *
 * @param {string | undefined} pumpId
 * @param {number} days De 1 a 62.
 */
export const usePumpHistory = (pumpId, days) =>
  useQuery({
    queryKey: ['water', 'history', pumpId, days],
    queryFn: () => apiFetch(`/water/pumps/${pumpId}/history?days=${days}`),
    enabled: Boolean(pumpId),
    refetchInterval: LIVE_REFRESH_MS,
  });

/**
 * Registra el nivel medido a mano de la fuente (`POST /water/pumps/{id}/levels`).
 *
 * @param {string | undefined} pumpId
 * @returns Mutación que recibe `{ level_l, measured_at }`.
 */
export const useRecordWaterLevel = (pumpId) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (level) =>
      apiFetch(`/water/pumps/${pumpId}/levels`, { method: 'POST', body: JSON.stringify(level) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['water'] }),
  });
};

/**
 * Da de alta una bomba en la finca que se ve (`POST /water/pumps`, solo el administrador).
 * Recibe el cuerpo de `pumpPayload`.
 */
export const useCreatePump = () => {
  const queryClient = useQueryClient();
  const { farm } = useCurrentFarm();
  return useMutation({
    mutationFn: (pump) =>
      apiFetch(withFarm('/water/pumps', farm?.id), { method: 'POST', body: JSON.stringify(pump) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['water'] }),
  });
};

/**
 * Cambia una bomba o los nodos que riega (`PATCH /water/pumps/{id}`, solo el administrador).
 *
 * @param {string | undefined} pumpId
 */
export const useUpdatePump = (pumpId) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (changes) =>
      apiFetch(`/water/pumps/${pumpId}`, { method: 'PATCH', body: JSON.stringify(changes) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['water'] }),
  });
};
