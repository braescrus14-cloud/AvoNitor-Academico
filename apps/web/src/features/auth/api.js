import { useMutation, useQueryClient } from '@tanstack/react-query';

import { apiFetch } from '@/lib/api/client';
import { completePasswordChange, saveSession } from '@/lib/auth/session';

/**
 * Inicia sesión con `POST /auth/login` y guarda el token si las credenciales son válidas.
 * Vacía la caché antes, para que en un celular compartido nadie vea, ni por un instante,
 * los datos que consultó la cuenta anterior (por ejemplo, si su sesión venció sin salir).
 *
 * @returns Mutación que recibe `{ email, password }`.
 */
export function useLogin() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (credentials) =>
      apiFetch('/auth/login', { method: 'POST', body: JSON.stringify(credentials) }),
    onSuccess: (session) => {
      queryClient.clear();
      saveSession(session);
    },
  });
}

/**
 * Cambia la contraseña con `POST /auth/password`. Un invitado queda activo y la sesión deja
 * de pedir el cambio; el token sigue sirviendo.
 *
 * @returns Mutación que recibe `{ current_password, new_password }`.
 */
export function useChangePassword() {
  return useMutation({
    mutationFn: (passwords) =>
      apiFetch('/auth/password', { method: 'POST', body: JSON.stringify(passwords) }),
    onSuccess: (user) => completePasswordChange(user),
  });
}
