import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';

/**
 * Cambia el estado de una alerta (`PATCH /alerts/{id}`): `seen` o `resolved`. Las
 * transiciones válidas las controla el core; si no se permite, la API responde 409.
 *
 * @returns Mutación que recibe `{ id, status }`.
 */
export const useUpdateAlertStatus = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status }) =>
      apiFetch(`/alerts/${id}`, { method: 'PATCH', body: JSON.stringify({ status }) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['alerts'] }),
  });
};

/**
 * Responde «¿Fue correcta?» a una alerta del modelo (`POST /alerts/{id}/feedback`, ADR 0013).
 * Solo las `anomaly` la aceptan: con otra, la API responde 409.
 *
 * @returns Mutación que recibe `{ id, correct }`.
 */
export const useAlertFeedback = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, correct }) =>
      apiFetch(`/alerts/${id}/feedback`, { method: 'POST', body: JSON.stringify({ correct }) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['alerts'] }),
  });
};

/**
 * Reglas con umbral de la finca que se ve (`GET /alerts/rules`). Cada una dice si
 * quien pregunta puede ajustarla (`editable`): el permiso lo decide la API.
 */
export const useAlertRules = () => {
  const { farm, isReady } = useCurrentFarm();
  return useQuery({
    queryKey: ['alert-rules', farm?.id],
    queryFn: () => apiFetch(withFarm('/alerts/rules', farm?.id)),
    enabled: isReady,
  });
};

/**
 * Ajusta el umbral, la gravedad o si la regla está activa (`PATCH /alerts/rules/{id}`). El
 * rango válido del umbral lo controla la API (400 con el motivo).
 *
 * @returns Mutación que recibe `{ id, changes }`.
 */
export const useUpdateAlertRule = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, changes }) =>
      apiFetch(`/alerts/rules/${id}`, { method: 'PATCH', body: JSON.stringify(changes) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['alert-rules'] }),
  });
};
