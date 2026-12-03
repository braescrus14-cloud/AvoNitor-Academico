/**
 * Recorrido de «Cómo funciona». El pulso va de una estación a otra por la ruta de la maqueta:
 * la sección avanza sola mientras se ve y la persona puede saltar a cualquier paso.
 */

/**
 * Tiempo que se queda cada paso antes de pasar al siguiente: alcanza para leer el texto
 * del paso (unas 25 palabras) sin que el recorrido se sienta lento.
 */
export const STEP_INTERVAL_MS = 5000;

/**
 * Paso que sigue al actual; después del último vuelve al primero.
 *
 * @param {number} index Paso actual, desde 0.
 * @param {number} count Número de pasos.
 * @returns {number}
 */
export function nextStep(index, count) {
  return (index + 1) % count;
}

/**
 * Largo de la ruta para una posición entre estaciones (0 en la primera, `n - 1` en la
 * última; los decimales caen entre dos estaciones).
 *
 * @param {number} position Posición del pulso entre estaciones.
 * @param {number[]} lengths Largo de la ruta en cada estación, en orden.
 * @returns {number}
 */
export function lengthAt(position, lengths) {
  const station = Math.min(lengths.length - 1, Math.floor(position));
  const next = Math.min(lengths.length - 1, station + 1);
  return lengths[station] + (lengths[next] - lengths[station]) * (position - station);
}
