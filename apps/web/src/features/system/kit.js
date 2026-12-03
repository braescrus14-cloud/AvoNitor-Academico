/**
 * Kit de sensores de un nodo en la pantalla Sistema › Sensores. Las reglas (modelos del
 * catálogo, tope de unidades) las valida el core; aquí solo se arma y se resume lo elegido.
 */

/**
 * Unidades de cada modelo del kit.
 *
 * @param {{ model: string, count: number }[]} items
 * @returns {Record<string, number>}
 */
export const countsOf = (items) =>
  Object.fromEntries(items.map((item) => [item.model, item.count]));

/**
 * Lo que se envía a `PUT /system/kits/{node_id}`: los modelos con al menos una unidad, en el
 * orden del catálogo.
 *
 * @param {Record<string, number>} counts
 * @param {{ model: string }[]} catalog
 */
export const itemsOf = (counts, catalog) =>
  catalog
    .filter((component) => (counts[component.model] ?? 0) > 0)
    .map((component) => ({ model: component.model, count: counts[component.model] }));

/**
 * Resumen corto del kit, como «YL-100 ×2 · DHT22 · LDR».
 *
 * @param {{ model: string, count: number }[]} items
 */
export const kitSummary = (items) =>
  items.map((item) => (item.count > 1 ? `${item.model} ×${item.count}` : item.model)).join(' · ');

/**
 * Si dos kits llevan lo mismo, sin importar el orden.
 *
 * @param {Record<string, number>} a
 * @param {Record<string, number>} b
 */
export function sameKit(a, b) {
  const models = new Set([...Object.keys(a), ...Object.keys(b)]);
  return [...models].every((model) => (a[model] ?? 0) === (b[model] ?? 0));
}
