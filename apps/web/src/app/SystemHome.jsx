import { Navigate } from 'react-router';

import { getSession } from '@/lib/auth/session';

import { systemItemsFor } from './navigation';

/**
 * Entrada de la pestaña Sistema: lleva a la primera sección que el usuario puede usar
 * (Usuarios para el administrador, Fincas y nodos para el técnico de mantenimiento).
 */
export function SystemHome() {
  const [first] = systemItemsFor(getSession()?.user);
  return <Navigate to={first?.to ?? '/'} replace />;
}
