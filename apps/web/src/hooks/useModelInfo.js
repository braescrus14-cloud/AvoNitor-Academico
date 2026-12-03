import { useQuery } from '@tanstack/react-query';

import { ApiError, apiFetch } from '@/lib/api/client';

/** La ficha cambia solo cuando se ejecuta el modelo; con un minuto basta. */
const MODEL_REFRESH_MS = 60_000;
const HTTP_NOT_FOUND = 404;

/**
 * Pide la ficha del modelo. Un 404 no es una falla: la API lo responde mientras no haya un
 * modelo de riego vigente registrado (`datos-api.md`, «Análisis»), así que se devuelve `null`
 * y la pantalla lo explica en vez de mostrar un error.
 *
 * @returns {Promise<object | null>}
 */
export async function fetchModelInfo() {
  try {
    return await apiFetch('/analysis/model');
  } catch (error) {
    if (error instanceof ApiError && error.status === HTTP_NOT_FOUND) return null;
    throw error;
  }
}

/**
 * Ficha del modelo en uso (`GET /analysis/model`): versión, algoritmo, métricas y hora de
 * la próxima ejecución programada (`next_run_at`), o `null` si aún no hay modelo. La usan el
 * análisis y el panel.
 */
export const useModelInfo = () =>
  useQuery({
    queryKey: ['analysis', 'model'],
    queryFn: fetchModelInfo,
    refetchInterval: MODEL_REFRESH_MS,
  });
