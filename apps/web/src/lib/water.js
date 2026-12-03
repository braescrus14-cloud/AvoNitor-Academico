/**
 * Cómo se muestran las bombas y su agua (`GET /water/pumps`). La web no calcula cuánta agua
 * queda: lo dice la API (`level.available_l`); aquí solo se traduce a palabras y medidas.
 */

/** Nombre de cada tipo de fuente. */
export const SOURCE_LABELS = { well: 'Pozo', tank: 'Tanque', network: 'Red' };

/** Rangos del histórico de litros: los que ofrece la pantalla de Riego. */
export const HISTORY_RANGES = [
  { value: '7', label: '7 días' },
  { value: '30', label: '30 días' },
];

/**
 * La bomba que riega un nodo, o `null` si ninguna lo tiene.
 *
 * @param {{ node_ids: string[] }[] | undefined} pumps
 * @param {string | undefined} nodeId
 */
export const pumpOfNode = (pumps, nodeId) =>
  pumps?.find((pump) => pump.node_ids.includes(nodeId)) ?? null;

/**
 * Alto de cada barra del histórico, de 0 a 1 respecto al día con más litros. Sin riego en
 * todo el periodo, todas en cero.
 *
 * @param {{ water_l: number }[]} days
 * @returns {number[]}
 */
export function barHeights(days) {
  const max = Math.max(0, ...days.map((day) => day.water_l));
  return days.map((day) => (max > 0 ? day.water_l / max : 0));
}
