import { useEffect, useRef } from 'react';
import { useNavigate } from 'react-router';
import { toast } from 'sonner';

import { severityDisplay } from '@/lib/alerts';

/** Cada severidad usa el aviso de sonner que le corresponde (color e ícono propios). */
const TOAST_BY_TONE = { danger: toast.error, warning: toast.warning, info: toast.info };

/**
 * Avisa con un toast cada alerta nueva que llega mientras la app está abierta, en cualquier
 * pantalla. Las que ya existían al entrar no se anuncian: para eso están el contador y la
 * pantalla de alertas.
 *
 * @param {{ id: number, severity: string, title: string, description: string }[] | undefined} alerts
 *   Alertas `new` de la API.
 */
export function useNewAlertToasts(alerts) {
  const navigate = useNavigate();
  const knownIdsRef = useRef(null);

  useEffect(() => {
    if (!alerts) return;
    if (knownIdsRef.current === null) {
      knownIdsRef.current = new Set(alerts.map((alert) => alert.id));
      return;
    }
    for (const alert of alerts) {
      if (knownIdsRef.current.has(alert.id)) continue;
      knownIdsRef.current.add(alert.id);
      const severity = severityDisplay(alert.severity);
      TOAST_BY_TONE[severity.tone](`${severity.label}: ${alert.title}`, {
        description: alert.description,
        action: { label: 'Ver', onClick: () => navigate('/alertas') },
      });
    }
  }, [alerts, navigate]);
}
