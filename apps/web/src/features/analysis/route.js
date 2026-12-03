/**
 * Geometría de la ruta del recorrido del análisis: dónde va cada parada sobre el mapa y la
 * curva que las une. Es solo dibujo; el orden de las etapas lo da la página.
 */

/** Alto de la ruta en unidades del lienzo (el ancho siempre es 100). */
export const ROUTE_HEIGHT = 100;

/**
 * Posición de cada parada, en % del ancho y del alto: repartidas a lo ancho y alternando
 * arriba y abajo para que la ruta serpentee como un camino en un mapa.
 *
 * @param {number} count Número de paradas.
 * @returns {{ x: number, y: number }[]}
 */
export function routeStops(count) {
  return Array.from({ length: count }, (_, index) => ({
    x: ((index + 0.5) / count) * 100,
    y: index % 2 === 0 ? 62 : 34,
  }));
}

/**
 * Curva SVG que pasa por las paradas `from`…`to` (incluidas), con tramos suaves: cada uno sale
 * horizontal de una parada y llega horizontal a la siguiente.
 *
 * @param {{ x: number, y: number }[]} stops
 * @param {number} [from]
 * @param {number} [to]
 * @returns {string} Atributo `d`; vacío si el tramo no tiene dos paradas.
 */
export function routePath(stops, from = 0, to = stops.length - 1) {
  const points = stops.slice(from, to + 1);
  if (points.length < 2) return '';
  return points
    .map((point, index) => {
      if (index === 0) return `M${point.x} ${point.y}`;
      const previous = points[index - 1];
      const middle = (previous.x + point.x) / 2;
      return `C${middle} ${previous.y} ${middle} ${point.y} ${point.x} ${point.y}`;
    })
    .join(' ');
}
