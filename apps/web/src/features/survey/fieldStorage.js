/**
 * Lo que el levantamiento guarda en este navegador para no perderlo en el campo (ADR 0012): el
 * borrador que se está marcando y los elementos que no se pudieron enviar por falta de red.
 * Va por finca. Si el almacenamiento está bloqueado (navegación privada), el levantamiento
 * sigue funcionando, solo que sin esa copia.
 */

const draftKey = (farmId) => `avonitor.survey.draft.${farmId}`;
const pendingKey = (farmId) => `avonitor.survey.pending.${farmId}`;

function read(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch (error) {
    console.warn(`No se pudo leer ${key} del navegador`, error);
    return fallback;
  }
}

function write(key, value) {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, JSON.stringify(value));
  } catch (error) {
    console.warn(`No se pudo guardar ${key} en el navegador`, error);
  }
}

/**
 * @param {string} farmId
 * @returns {object | null} El borrador guardado, o `null` si no hay.
 */
export const readDraft = (farmId) => read(draftKey(farmId), null);

/**
 * @param {string} farmId
 * @param {object | null} draft `null` lo borra.
 */
export const writeDraft = (farmId, draft) => write(draftKey(farmId), draft);

/**
 * @param {string} farmId
 * @returns {{ localId: string, feature: object }[]} Los elementos sin enviar, en orden.
 */
export const readPending = (farmId) => read(pendingKey(farmId), []);

/**
 * @param {string} farmId
 * @param {{ localId: string, feature: object }[]} items Vacío los borra.
 */
export const writePending = (farmId, items) =>
  write(pendingKey(farmId), items.length ? items : null);
