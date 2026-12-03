/**
 * Posición de un valor dentro de un rango, en porcentaje de 0 a 100, para dibujar barras y
 * medidores. Los valores fuera del rango se recortan a los extremos.
 *
 * @param {number | null | undefined} value
 * @param {[number, number]} range Mínimo y máximo, p. ej. el rango del contrato.
 * @returns {number | null} `null` si no hay valor, para no pintar una barra vacía como cero.
 */
export function toScalePct(value, [min, max]) {
  if (value === null || value === undefined || Number.isNaN(value)) return null;
  const pct = ((value - min) / (max - min)) * 100;
  return Math.min(100, Math.max(0, pct));
}
