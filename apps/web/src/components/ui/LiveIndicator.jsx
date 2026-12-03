import { useNow } from '@/hooks/useNow';
import { formatTimeAgo } from '@/lib/format';

const LABELS = { live: 'En vivo', error: 'Sin conexión', connecting: 'Conectando…' };

/**
 * Señal de que los datos están vivos: un punto que late con cada respuesta nueva, el texto
 * "En vivo" y hace cuánto llegó el último dato. Si la consulta falla lo dice con palabras
 * ("Sin conexión · reintentando"), no solo con el color.
 *
 * @param {{ updatedAt: number, isError: boolean, compact?: boolean, className?: string }} props
 *   `updatedAt` es `dataUpdatedAt` de TanStack Query (0 mientras no hay datos); `compact`
 *   deja solo el punto y la palabra, para la barra superior del celular.
 */
export function LiveIndicator({ updatedAt, isError, compact = false, className = '' }) {
  const now = useNow();
  const state = isError ? 'error' : updatedAt ? 'live' : 'connecting';
  const classes = ['live', `live--${state}`, compact && 'live--compact', className]
    .filter(Boolean)
    .join(' ');

  return (
    <span className={classes}>
      {/* La clave cambia con cada dato nuevo: el punto vuelve a latir. */}
      <span key={updatedAt} className="live__dot" aria-hidden="true" />
      <strong className="live__label">{LABELS[state]}</strong>
      {!compact && state === 'live' && (
        <span className="live__ago tabular">{formatTimeAgo(updatedAt, now)}</span>
      )}
      {!compact && state === 'error' && <span className="live__ago">reintentando</span>}
    </span>
  );
}
