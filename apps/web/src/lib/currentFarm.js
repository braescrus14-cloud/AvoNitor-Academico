/**
 * Finca que se está viendo, para quien ve varias (el administrador). Se recuerda en este
 * navegador; si falta o ya no existe, `useCurrentFarm` toma la primera.
 */

const STORAGE_KEY = 'avonitor.currentFarm';
const listeners = new Set();

function readStored() {
  try {
    return localStorage.getItem(STORAGE_KEY);
  } catch (error) {
    // Navegación privada o almacenamiento bloqueado: se usa la primera finca.
    console.warn('No se pudo leer la finca elegida', error);
    return null;
  }
}

let selectedFarmId = readStored();

/** @returns {string | null} El identificador elegido, o `null` si no se ha elegido. */
export const getSelectedFarmId = () => selectedFarmId;

/**
 * Cambia la finca que se ve en toda la app.
 *
 * @param {string} farmId
 */
export function selectFarm(farmId) {
  selectedFarmId = farmId;
  try {
    localStorage.setItem(STORAGE_KEY, farmId);
  } catch (error) {
    console.warn('No se pudo recordar la finca elegida', error);
  }
  listeners.forEach((listener) => listener());
}

/**
 * @param {() => void} listener
 * @returns {() => void} Cancela la suscripción.
 */
export function subscribeSelectedFarm(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/**
 * La ruta con `farm_id`: la API responde 400 a quien ve varias fincas y no dice cuál.
 *
 * @param {string} path
 * @param {string | undefined} farmId Sin él, la ruta tal cual.
 */
export function withFarm(path, farmId) {
  if (!farmId) return path;
  const separator = path.includes('?') ? '&' : '?';
  return `${path}${separator}farm_id=${encodeURIComponent(farmId)}`;
}
