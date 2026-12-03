import { Outlet, useLocation } from 'react-router';

import { EmptyState } from '@/components/ui/EmptyState';
import { getSession } from '@/lib/auth/session';

import { canOpenSystemPath } from './navigation';

/**
 * Protege la sección Sistema. La API es la que niega el acceso (403); esto solo evita que
 * alguien llegue por un enlace guardado a una pantalla que no puede usar: el agricultor a
 * cualquiera de Sistema y el técnico de mantenimiento a las del administrador.
 */
export function RequireSystemAccess() {
  const { pathname } = useLocation();
  if (!canOpenSystemPath(getSession()?.user, pathname)) {
    return (
      <EmptyState icon="shield" message="Esta sección es solo para el administrador del sistema." />
    );
  }
  return <Outlet />;
}
