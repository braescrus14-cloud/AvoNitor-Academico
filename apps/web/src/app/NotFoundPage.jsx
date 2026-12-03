import { Link } from 'react-router';

import { EmptyState } from '@/components/ui/EmptyState';

import { CONSOLE_PATH } from './navigation';

/**
 * Ruta interna que no existe (un enlace viejo o mal escrito). Antes llevaba a la finca sin
 * avisar y parecía que el enlace funcionaba; ahora lo dice y ofrece volver.
 */
export function NotFoundPage() {
  return (
    <EmptyState icon="compass" message="Esta página no existe.">
      <Link to={CONSOLE_PATH} className="button button--secondary button--md">
        Ir a la finca
      </Link>
    </EmptyState>
  );
}
