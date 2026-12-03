import { errorReason } from '@/lib/api/client';

import { Button } from './Button';
import { EmptyState } from './EmptyState';
import { Icon } from './Icon';

/**
 * Pinta los estados comunes de una consulta de TanStack Query (docs/diseno/README.md):
 * esqueleto mientras carga (conserva la forma de la pantalla para que no salte), error con
 * reintento y vacío. Si hay datos, delega en `children`.
 *
 * @param {{
 *   query: import('@tanstack/react-query').UseQueryResult,
 *   isEmpty?: (data: unknown) => boolean,
 *   emptyMessage?: string,
 *   emptyIcon?: string,
 *   skeleton?: { count?: number, height?: number },
 *   children: (data: unknown) => import('react').ReactNode,
 * }} props `skeleton` define cuántos bloques y de qué alto (px) se muestran al cargar.
 */
export function QueryState({
  query,
  isEmpty,
  emptyMessage = 'No hay datos.',
  emptyIcon,
  skeleton = {},
  children,
}) {
  if (query.isPending) {
    const { count = 1, height = 160 } = skeleton;
    return (
      <div className="skeleton-group" role="status">
        <span className="visually-hidden">Cargando…</span>
        {Array.from({ length: count }, (_, index) => (
          <div key={index} className="skeleton" style={{ height }} />
        ))}
      </div>
    );
  }
  if (query.isError) {
    return (
      <div className="state-error" role="alert">
        <Icon name="wifiOff" size={24} />
        <p>
          <strong>No se pudieron cargar los datos.</strong>
          <span className="muted"> {errorReason(query.error)}</span>
        </p>
        <Button variant="secondary" size="sm" icon="history" onClick={() => query.refetch()}>
          Reintentar
        </Button>
      </div>
    );
  }
  if (isEmpty?.(query.data)) {
    return <EmptyState icon={emptyIcon} message={emptyMessage} />;
  }
  return children(query.data);
}
