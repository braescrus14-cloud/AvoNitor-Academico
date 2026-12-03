import { toDisplayNumber } from '@/lib/variables';

/** Nodos que se comparan a la vez: con más, las líneas se enredan y los colores no alcanzan. */
export const MAX_COMPARED_NODES = 3;
/** Color de cada nodo comparado, en el orden en que se eligieron. */
export const COMPARE_TONES = [
  'var(--series-node-1)',
  'var(--series-node-2)',
  'var(--series-node-3)',
];

/**
 * Suma o quita un elemento de una selección múltiple con tope. Nunca la deja vacía (siempre
 * hay algo que ver) y, llena, no suma más.
 *
 * @param {string[]} selected
 * @param {string} value
 * @param {number} max
 * @returns {string[]}
 */
export function toggleLimited(selected, value, max) {
  if (selected.includes(value)) {
    return selected.length > 1 ? selected.filter((item) => item !== value) : selected;
  }
  return selected.length < max ? [...selected, value] : selected;
}

/**
 * Une las series agregadas de varios nodos en filas para la gráfica: una por instante, con el
 * promedio de cada nodo en su columna (`null` si ese nodo no tiene dato a esa hora).
 *
 * @param {{ nodeId: string, points: { ts: string, avg: number }[] }[]} series
 * @param {object} variable Definición de lib/variables.js (para pasar la luz a %).
 * @returns {{ time: number, [nodeId: string]: number | null }[]}
 */
export function mergeSeries(series, variable) {
  const rows = new Map();
  for (const { nodeId, points } of series) {
    for (const point of points) {
      const time = Date.parse(point.ts);
      if (!rows.has(time)) {
        rows.set(time, { time, ...Object.fromEntries(series.map((item) => [item.nodeId, null])) });
      }
      rows.get(time)[nodeId] = toDisplayNumber(variable, point.avg);
    }
  }
  return [...rows.values()].sort((a, b) => a.time - b.time);
}
