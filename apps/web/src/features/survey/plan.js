/**
 * Plano en planta del levantamiento: lleva longitud y latitud a coordenadas de un SVG. Es una
 * proyección para dibujar, no para medir (las medidas las da la API).
 */

// Metros por grado de latitud (radio medio de la Tierra).
const METERS_PER_DEGREE = 111_195;
// Largos de la barra de escala, en metros: se elige el que ocupe cerca de un cuarto del ancho.
const SCALE_STEPS_M = [5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000];
const SCALE_SHARE = 0.25;
// Lado mínimo del encuadre: un solo punto no tiene tamaño y se vería con un zoom absurdo.
const MIN_SPAN_M = 40;

/** Todas las posiciones `[lon, lat]` de una figura GeoJSON. */
export function positionsOf(geometry) {
  if (!geometry) return [];
  if (geometry.type === 'Point') return [geometry.coordinates];
  if (geometry.type === 'LineString') return geometry.coordinates;
  return geometry.coordinates[0] ?? [];
}

/**
 * Proyección que encuadra todas las posiciones en `width` × `height` con `pad` de margen, sin
 * deformar: un metro al este mide lo mismo que un metro al norte.
 *
 * @param {[number, number][]} positions
 * @param {number} width
 * @param {number} height
 * @param {number} pad
 * @returns {{
 *   project: (position: [number, number]) => [number, number],
 *   unproject: (point: [number, number]) => [number, number],
 *   metersPerPx: number,
 * } | null} `unproject` es la inversa de `project`: del punto del plano a `[lon, lat]`.
 *   `null` sin posiciones.
 */
export function planProjection(positions, width, height, pad) {
  if (positions.length === 0) return null;
  const lats = positions.map((p) => p[1]);
  const midLat = (Math.min(...lats) + Math.max(...lats)) / 2;
  const metersPerLon = METERS_PER_DEGREE * Math.cos((midLat * Math.PI) / 180);
  const toMeters = ([lon, lat]) => [lon * metersPerLon, lat * METERS_PER_DEGREE];
  const xs = positions.map((p) => toMeters(p)[0]);
  const ys = positions.map((p) => toMeters(p)[1]);
  const spanX = Math.max(Math.max(...xs) - Math.min(...xs), MIN_SPAN_M);
  const spanY = Math.max(Math.max(...ys) - Math.min(...ys), MIN_SPAN_M);
  const scale = Math.min((width - 2 * pad) / spanX, (height - 2 * pad) / spanY);
  const centerX = (Math.min(...xs) + Math.max(...xs)) / 2;
  const centerY = (Math.min(...ys) + Math.max(...ys)) / 2;
  return {
    project: (position) => {
      const [x, y] = toMeters(position);
      // El norte va arriba: la y del SVG crece hacia abajo.
      return [width / 2 + (x - centerX) * scale, height / 2 - (y - centerY) * scale];
    },
    unproject: ([px, py]) => [
      (centerX + (px - width / 2) / scale) / metersPerLon,
      (centerY - (py - height / 2) / scale) / METERS_PER_DEGREE,
    ],
    metersPerPx: 1 / scale,
  };
}

/**
 * El `d` de un `<path>` para una línea o un polígono (cerrado con `Z`).
 *
 * @param {{ type: string, coordinates: any }} geometry
 * @param {(position: [number, number]) => [number, number]} project
 */
export function pathOf(geometry, project) {
  const points = positionsOf(geometry).map(project);
  const d = points.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join(' ');
  return geometry.type === 'Polygon' ? `${d} Z` : d;
}

/**
 * La barra de escala: un largo redondo en metros y cuántos píxeles mide.
 *
 * @param {number} metersPerPx
 * @param {number} width Ancho del plano en píxeles.
 * @returns {{ meters: number, px: number }}
 */
export function scaleBar(metersPerPx, width) {
  const target = width * SCALE_SHARE * metersPerPx;
  const meters = SCALE_STEPS_M.reduce((best, step) =>
    Math.abs(step - target) < Math.abs(best - target) ? step : best,
  );
  return { meters, px: meters / metersPerPx };
}

/**
 * Dos esquinas a `halfSpanM` metros de `center`, para que el encuadre del plano las incluya.
 * Al marcar tocando el plano, el encuadre no debe moverse con cada punto: si se mueve, la
 * figura queda lejos de donde se tocó.
 *
 * @param {[number, number]} center `[lon, lat]`.
 * @param {number} halfSpanM
 * @returns {[number, number][]}
 */
export function frameAround([lon, lat], halfSpanM) {
  const dLat = halfSpanM / METERS_PER_DEGREE;
  const dLon = halfSpanM / (METERS_PER_DEGREE * Math.cos((lat * Math.PI) / 180));
  return [
    [lon - dLon, lat - dLat],
    [lon + dLon, lat + dLat],
  ];
}
