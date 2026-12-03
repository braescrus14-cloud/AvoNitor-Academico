import { useEffect, useRef } from 'react';

import { apiFetch } from '@/lib/api/client';

/** Máximo de ids por aviso que acepta `POST /alerts/displayed`. */
const MAX_IDS_PER_REPORT = 200;

/**
 * Avisa a la API que la web mostró estas alertas (`POST /alerts/displayed`). La API guarda la
 * hora de la primera vez para medir la latencia de V5 (P-10).
 *
 * @param {string[]} alertIds
 * @returns {Promise<null>}
 */
export const reportDisplayedAlerts = (alertIds) =>
  apiFetch('/alerts/displayed', {
    method: 'POST',
    body: JSON.stringify({ alert_ids: alertIds }),
  });

/**
 * Cada alerta nueva que llega a la web (contador, avisos y listas) se avisa una vez por
 * sesión. Si el aviso falla, esas alertas se vuelven a avisar en la próxima consulta: la hora
 * guardada sería unos segundos más tarde, pero no se pierde.
 *
 * @param {{ id: string }[] | undefined} alerts Alertas `new` de la API.
 */
export function useReportDisplayedAlerts(alerts) {
  const reportedRef = useRef(new Set());

  useEffect(() => {
    if (!alerts) return;
    const ids = alerts
      .map((alert) => alert.id)
      .filter((id) => !reportedRef.current.has(id))
      .slice(0, MAX_IDS_PER_REPORT);
    if (ids.length === 0) return;
    ids.forEach((id) => reportedRef.current.add(id));
    reportDisplayedAlerts(ids).catch((error) => {
      ids.forEach((id) => reportedRef.current.delete(id));
      console.warn('No se pudo avisar que se mostraron las alertas; se reintenta.', error);
    });
  }, [alerts]);
}
