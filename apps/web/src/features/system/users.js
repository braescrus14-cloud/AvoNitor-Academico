/**
 * Resumen y filtro de la lista de usuarios de Sistema › Usuarios. Los permisos los decide la
 * API; aquí solo se cuenta y se busca en lo que devuelve `GET /users`.
 */

/** Filtros de tipo de cuenta; `all` muestra todas. */
export const ROLE_FILTERS = [
  { value: 'all', label: 'Todos' },
  { value: 'farmer', label: 'Agricultores' },
  { value: 'admin', label: 'Administradores' },
  { value: 'technician', label: 'Técnicos' },
];

/**
 * Cuántos usuarios hay de cada tipo y cuántos aún no cambian su contraseña temporal.
 *
 * @param {{ role: string, status: string }[]} users
 */
export function userSummary(users) {
  return {
    total: users.length,
    admins: users.filter((user) => user.role === 'admin').length,
    farmers: users.filter((user) => user.role === 'farmer').length,
    technicians: users.filter((user) => user.role === 'technician').length,
    pending: users.filter((user) => user.status === 'invited').length,
  };
}

/**
 * Usuarios del tipo elegido cuyo nombre o correo contiene el texto, sin importar mayúsculas
 * ni tildes.
 *
 * @param {{ name: string, email: string, role: string }[]} users
 * @param {{ query: string, role: string }} filters
 */
export function filterUsers(users, { query, role }) {
  const needle = normalize(query.trim());
  return users.filter(
    (user) =>
      (role === 'all' || user.role === role) &&
      (!needle || normalize(`${user.name} ${user.email}`).includes(needle)),
  );
}

const normalize = (text) =>
  text
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase();
