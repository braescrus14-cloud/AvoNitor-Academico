import { useNow } from '@/hooks/useNow';
import { formatCountdown } from '@/lib/format';

import { Icon } from './Icon';

/**
 * Cuenta regresiva hasta la próxima ejecución programada del modelo de riego. La hora la
 * da la API (`next_run_at` de `GET /analysis/model`); aquí solo se descuenta.
 *
 * @param {{ nextRunAt?: string }} props
 */
export function NextRunCountdown({ nextRunAt }) {
  const now = useNow();
  if (!nextRunAt) return null;
  const remainingMs = Date.parse(nextRunAt) - now;

  return (
    <p className="next-run">
      <Icon name="clock" size={16} />
      {remainingMs > 0 ? (
        <>
          Próximo análisis automático en{' '}
          <strong className="tabular">{formatCountdown(remainingMs)}</strong>
        </>
      ) : (
        <strong>Analizando con los datos más recientes…</strong>
      )}
    </p>
  );
}
