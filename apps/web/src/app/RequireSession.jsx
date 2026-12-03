import { useSyncExternalStore } from 'react';
import { Navigate, Outlet, useLocation } from 'react-router';

import { hasSession, passwordChangeRequired, subscribeSession } from '@/lib/auth/session';

import { passwordChangeRedirect, signedOutRedirect } from './navigation';

/**
 * Protege las rutas internas: sin sesión, la raíz lleva a la presentación y el resto a
 * `/login`, que recuerda a dónde iba el usuario para devolverlo ahí después de entrar.
 * Escucha la sesión, así que un token vencido o un cierre de sesión en otra pestaña
 * también sacan a la persona.
 *
 * Quien entró con una contraseña temporal solo puede ir a cambiarla: la API responde 403 en
 * todo lo demás hasta entonces. Después vuelve a donde iba.
 */
export function RequireSession() {
  const location = useLocation();
  const signedIn = useSyncExternalStore(subscribeSession, hasSession);
  const mustChange = useSyncExternalStore(subscribeSession, passwordChangeRequired);
  if (!signedIn) {
    const redirect = signedOutRedirect(location.pathname);
    return <Navigate to={redirect.to} replace state={redirect.state} />;
  }
  const toChange = passwordChangeRedirect(location.pathname, mustChange);
  if (toChange) return <Navigate to={toChange.to} replace state={toChange.state} />;
  return <Outlet />;
}
