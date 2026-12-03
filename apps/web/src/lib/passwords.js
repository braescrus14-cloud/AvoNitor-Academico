/** Los mismos límites que la API (`MIN_PASSWORD_CHARS` y `MAX_PASSWORD_CHARS` del core). */
export const MIN_PASSWORD_CHARS = 8;
export const MAX_PASSWORD_CHARS = 128;
/** Largo de la contraseña temporal que se genera: de sobra sobre el mínimo, fácil de dictar. */
export const TEMPORARY_PASSWORD_CHARS = 12;
/** Sin letras ni números que se confunden al dictarlos o copiarlos a mano (0/O, 1/l/I). */
const READABLE_CHARS = 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789';

/**
 * Contraseña temporal al azar para un usuario nuevo, con el generador criptográfico del
 * navegador. El administrador se la entrega en persona y la persona la cambia al entrar.
 *
 * @param {number} [length]
 * @returns {string}
 */
export function generateTemporaryPassword(length = TEMPORARY_PASSWORD_CHARS) {
  const values = crypto.getRandomValues(new Uint32Array(length));
  return Array.from(values, (value) => READABLE_CHARS[value % READABLE_CHARS.length]).join('');
}
