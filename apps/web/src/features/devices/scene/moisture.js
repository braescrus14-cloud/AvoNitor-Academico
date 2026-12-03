/**
 * Capa de humedad del suelo del croquis: entre los nodos el valor se interpola por distancia
 * inversa (IDW) para pintar el terreno. Es solo una ayuda visual; el dato medido es el de
 * cada nodo y así lo dice la leyenda.
 */

/**
 * Escala de color de la capa: por debajo de 15 % se pinta todo seco y por encima de 55 %
 * todo húmedo. Cubre el rango habitual del suelo con riego; no indica si un valor es bueno.
 */
export const MOISTURE_SCALE_PCT = [15, 55];
/** Suaviza la interpolación junto a cada nodo (m²), para que no haya un punto saturado. */
const IDW_SOFTENING_M2 = 36;
/** Metros fuera del límite de la finca en los que la capa se desvanece. */
const FADE_M = 18;

/**
 * Humedad interpolada en un punto a partir de los nodos con dato.
 *
 * @param {number} x
 * @param {number} z
 * @param {{ x: number, z: number, soil: number | null }[]} sources
 * @returns {number | null} `null` si ningún nodo tiene dato.
 */
export function moistureAt(x, z, sources) {
  let weighted = 0;
  let weights = 0;
  for (const source of sources) {
    if (typeof source.soil !== 'number') continue;
    const weight = 1 / ((source.x - x) ** 2 + (source.z - z) ** 2 + IDW_SOFTENING_M2);
    weighted += weight * source.soil;
    weights += weight;
  }
  return weights ? weighted / weights : null;
}

/**
 * Posición de un valor en la escala de color, de 0 (seco) a 1 (húmedo).
 *
 * @param {number} soilPct
 */
export const moistureLevel = (soilPct) =>
  Math.min(
    1,
    Math.max(
      0,
      (soilPct - MOISTURE_SCALE_PCT[0]) / (MOISTURE_SCALE_PCT[1] - MOISTURE_SCALE_PCT[0]),
    ),
  );

/**
 * Cuánto se ve la capa en un punto: 1 dentro de la finca y baja a 0 en `FADE_M` metros.
 *
 * @param {number} x
 * @param {number} z
 * @param {{ halfX: number, halfZ: number }} bounds
 */
export function insideFarm(x, z, { halfX, halfZ }) {
  const outside = Math.max(Math.abs(x) - halfX, Math.abs(z) - halfZ, 0);
  return Math.max(0, 1 - outside / FADE_M);
}
