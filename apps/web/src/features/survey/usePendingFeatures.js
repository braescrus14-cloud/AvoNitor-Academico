import { useCallback, useEffect, useRef, useState } from 'react';
import { toast } from 'sonner';

import { ApiError, errorReason } from '@/lib/api/client';

import { useCreateFeature } from './api';
import { readPending, writePending } from './fieldStorage';

/**
 * Respuestas de la API que rechazan el elemento mismo (figura inválida, lote que no existe,
 * duplicado): reintentarlo no sirve.
 */
const REJECTED_STATUSES = new Set([400, 404, 409, 422]);

/**
 * Si conviene guardar el elemento y reintentar después en vez de descartarlo: sin red, con la
 * sesión vencida (401) o sin permiso (403) y con la API o el proxy caídos (5xx). Descartarlo
 * en esos casos perdía lo levantado en campo.
 *
 * @param {unknown} error
 */
export const shouldRetryLater = (error) =>
  !(error instanceof ApiError) || !REJECTED_STATUSES.has(error.status);

/**
 * Elementos marcados sin red: quedan en este navegador y se envían solos al volver la conexión
 * (o con «Enviar ahora»). Uno que la API rechace por sí mismo (400, 404, 409, 422) se descarta
 * con un aviso del motivo, para que no bloquee a los demás.
 *
 * @param {string} farmId
 * @returns {{
 *   items: { localId: string, feature: object }[],
 *   add: (feature: object) => void,
 *   sendAll: () => Promise<void>,
 *   isSending: boolean,
 * }}
 */
export function usePendingFeatures(farmId) {
  const createFeature = useCreateFeature();
  const [items, setItems] = useState(() => readPending(farmId));
  const [isSending, setIsSending] = useState(false);
  const sending = useRef(false);

  const store = useCallback(
    (next) => {
      writePending(farmId, next);
      setItems(next);
    },
    [farmId],
  );

  const add = (feature) =>
    store([...readPending(farmId), { localId: crypto.randomUUID(), feature }]);

  const { mutateAsync } = createFeature;
  const sendAll = useCallback(async () => {
    const queue = readPending(farmId);
    if (sending.current || queue.length === 0) return;
    sending.current = true;
    setIsSending(true);
    let sent = 0;
    let left = queue;
    for (const item of queue) {
      try {
        await mutateAsync({ farmId, feature: item.feature });
        sent += 1;
      } catch (error) {
        // Sin red, sin sesión o con la API caída se detiene y espera; lo demás queda en cola.
        if (shouldRetryLater(error)) break;
        toast.error('Un elemento sin enviar no se guardó', { description: errorReason(error) });
      }
      left = left.filter((other) => other.localId !== item.localId);
      store(left);
    }
    sending.current = false;
    setIsSending(false);
    if (sent > 0)
      toast.success(`${sent} ${sent === 1 ? 'elemento enviado' : 'elementos enviados'}`);
  }, [farmId, mutateAsync, store]);

  // Al abrir la pantalla y al volver la red se envía lo que quedó pendiente.
  useEffect(() => {
    if (navigator.onLine) sendAll();
    window.addEventListener('online', sendAll);
    return () => window.removeEventListener('online', sendAll);
  }, [sendAll]);

  return { items, add, sendAll, isSending };
}
