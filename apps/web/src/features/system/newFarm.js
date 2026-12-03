/**
 * Asignar una finca recién creada a agricultores. La API reemplaza la lista completa de
 * fincas de cada uno (`PUT /users/{id}/farms`), así que a cada elegido se le envían las que ya
 * tenía más la nueva.
 */

/**
 * Agricultores que pueden recibir la finca: los activos o invitados con rol `farmer`.
 *
 * @param {{ id: number, role: string, status: string }[]} users
 * @returns {typeof users}
 */
export const assignableFarmers = (users) =>
  users.filter((user) => user.role === 'farmer' && user.status !== 'disabled');

/**
 * Lo que se envía por cada agricultor elegido para que también vea `farmId`.
 *
 * @param {{ id: number, farm_ids?: string[] }[]} users Todos los usuarios.
 * @param {number[]} userIds Los elegidos.
 * @param {string} farmId Identificador de la finca nueva.
 * @returns {{ userId: number, farmIds: string[] }[]}
 */
export function farmAssignments(users, userIds, farmId) {
  return users
    .filter((user) => userIds.includes(user.id))
    .map((user) => {
      const current = user.farm_ids ?? [];
      return {
        userId: user.id,
        farmIds: current.includes(farmId) ? current : [...current, farmId],
      };
    });
}
