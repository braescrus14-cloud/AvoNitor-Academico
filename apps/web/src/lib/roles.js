/**
 * Tipos de usuario de la plataforma y cómo se nombran en pantalla. El rol llega en la
 * sesión (`user.role`); la API es la que niega el acceso, la web solo oculta lo que no toca.
 */
export const ROLE_DISPLAY = {
  farmer: { label: 'Administrador agrícola', short: 'Agrícola', icon: 'sprout' },
  admin: { label: 'Administrador del sistema', short: 'Sistema', icon: 'shield' },
  // [PROVISIONAL] Pedido en las pruebas con usuarios; la coordinación confirma sus permisos.
  technician: { label: 'Técnico de mantenimiento', short: 'Técnico', icon: 'wrench' },
};

/**
 * Indica si el usuario administra el sistema: usuarios, fincas y lotes, bombas y todo lo
 * de Sistema.
 *
 * @param {{ role?: string } | undefined} user
 * @returns {boolean}
 */
export function isSystemAdmin(user) {
  return user?.role === 'admin';
}

/**
 * Indica si el usuario mantiene los nodos: alta y edición, conexión, sensores, levantamiento
 * de la finca y servicio climático. Son el administrador y el técnico de mantenimiento
 * [PROVISIONAL], como `MaintainerUser` en la API.
 *
 * @param {{ role?: string } | undefined} user
 * @returns {boolean}
 */
export function canMaintainNodes(user) {
  return user?.role === 'admin' || user?.role === 'technician';
}

/**
 * Indica si el rol ve todas las fincas sin que se le asignen (como `ALL_FARMS_ROLES` en el
 * core); a un agricultor se le asignan las suyas.
 *
 * @param {string | undefined} role
 * @returns {boolean}
 */
export function seesAllFarms(role) {
  return role === 'admin' || role === 'technician';
}
