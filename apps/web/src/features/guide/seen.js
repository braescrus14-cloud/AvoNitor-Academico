/**
 * Recuerda en este navegador quién ya vio la guía de primer uso, por usuario: en un
 * computador compartido de la finca, cada persona la ve la primera vez que entra.
 *
 * Si el almacenamiento está bloqueado (navegación privada), la guía se muestra de nuevo; no
 * es grave y no impide usar la plataforma.
 */

/**
 * Versión de la guía. Se sube cuando cambian sus pasos de forma que valga la pena volver a
 * mostrarla a quien ya la vio.
 */
export const GUIDE_VERSION = 1;

const keyFor = (userId) => `avonitor.guide.v${GUIDE_VERSION}.${userId}`;

/**
 * @param {string | undefined} userId
 * @returns {boolean} Si ese usuario ya vio (o saltó) esta versión de la guía.
 */
export function hasSeenGuide(userId) {
  if (!userId) return true;
  try {
    return localStorage.getItem(keyFor(userId)) === 'seen';
  } catch (error) {
    console.warn('No se pudo leer si la guía ya se vio', error);
    return false;
  }
}

/**
 * Anota que el usuario vio o saltó la guía.
 *
 * @param {string | undefined} userId
 */
export function markGuideSeen(userId) {
  if (!userId) return;
  try {
    localStorage.setItem(keyFor(userId), 'seen');
  } catch (error) {
    console.warn('No se pudo recordar que la guía ya se vio', error);
  }
}
