/** Margen a cada lado de la escala compartida, en fracción del rango de los datos. */
const SCALE_PADDING = 0.1;

/**
 * Escala común para comparar el rango mínimo–máximo de varios nodos en una variable: va del
 * menor mínimo al mayor máximo con un margen, sin salirse del rango posible de la variable.
 * Con la escala completa del contrato (p. ej. −20 a 60 °C) las barras quedarían diminutas.
 *
 * @param {{ min: number | null, max: number | null }[]} stats Ya en unidades de pantalla.
 * @param {[number, number]} limits Rango posible de la variable.
 * @returns {[number, number]}
 */
export function sharedScale(stats, [lower, upper]) {
  const values = stats.flatMap((item) => [item.min, item.max]).filter((v) => v !== null);
  if (values.length === 0) return [lower, upper];
  const low = Math.min(...values);
  const high = Math.max(...values);
  // Un rango de cero (todo igual) se abre una unidad para que la barra se vea.
  const pad = (high - low || 1) * SCALE_PADDING;
  return [Math.max(lower, low - pad), Math.min(upper, high + pad)];
}

/**
 * Proporción de una parte sobre un total, en %, para las barras de las cifras clave. Sin
 * total devuelve `null` (no hay nada que comparar).
 *
 * @param {number} part
 * @param {number} total
 */
export const shareOf = (part, total) => (total > 0 ? (part / total) * 100 : null);
