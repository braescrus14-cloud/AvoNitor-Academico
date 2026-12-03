/** Predicciones por página en la tabla del análisis. */
export const PREDICTIONS_PAGE_SIZE = 10;

/** Filtro por resultado de la tabla de predicciones. */
export const RESULT_FILTERS = [
  { value: 'all', label: 'Todas' },
  { value: 'irrigate', label: 'Regar' },
  { value: 'skip', label: 'No regar' },
];

/**
 * Las ejecuciones que pasan el filtro por resultado, en el orden de la API.
 *
 * @param {{ irrigation_recommended: boolean }[]} runs
 * @param {'all' | 'irrigate' | 'skip'} result
 */
export function filterRuns(runs, result) {
  if (result === 'all') return runs;
  return runs.filter((run) => run.irrigation_recommended === (result === 'irrigate'));
}

/**
 * Una página de una lista. Una página fuera de rango se corrige a la última que existe (pasa
 * al filtrar y quedar menos elementos).
 *
 * @template T
 * @param {T[]} items
 * @param {number} page Desde 1.
 * @param {number} [size]
 * @returns {{ items: T[], page: number, pages: number }}
 */
export function pageOf(items, page, size = PREDICTIONS_PAGE_SIZE) {
  const pages = Math.max(1, Math.ceil(items.length / size));
  const current = Math.min(Math.max(1, page), pages);
  return { items: items.slice((current - 1) * size, current * size), page: current, pages };
}

/**
 * Cuántas ejecuciones hubo y cuántas recomendaron regar: el resumen de la franja de 24 h.
 *
 * @param {{ irrigation_recommended: boolean }[]} runs
 */
export function countRecommended(runs = []) {
  const irrigate = runs.filter((run) => run.irrigation_recommended).length;
  return { total: runs.length, irrigate, skip: runs.length - irrigate };
}
