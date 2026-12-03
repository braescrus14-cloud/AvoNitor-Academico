/**
 * Geometría de una mini gráfica (sparkline) en coordenadas SVG. Es solo dibujo: escala los
 * valores al alto disponible para que se vea la forma de la serie, no su magnitud.
 */

/**
 * @param {(number | null)[]} values Serie en orden cronológico; los `null` (sensor sin dato)
 *   se saltan y la línea une los puntos vecinos.
 * @param {{ width: number, height: number, padding?: number }} box
 * @returns {{ line: string, area: string, last: { x: number, y: number } } | null}
 *   `null` si hay menos de dos valores, porque no hay línea que dibujar.
 */
export function buildSparkline(values, { width, height, padding = 3 }) {
  const points = values
    .map((value, index) => ({ value, index }))
    .filter((point) => typeof point.value === 'number');
  if (points.length < 2) return null;

  const numbers = points.map((point) => point.value);
  const min = Math.min(...numbers);
  const max = Math.max(...numbers);
  const span = max - min;
  const stepX = (width - padding * 2) / (values.length - 1);
  const toY = (value) =>
    // Una serie plana se dibuja en la mitad, no pegada al borde.
    span === 0 ? height / 2 : padding + (1 - (value - min) / span) * (height - padding * 2);

  const coords = points.map((point) => ({
    x: round(padding + point.index * stepX),
    y: round(toY(point.value)),
  }));
  const line = coords.map(({ x, y }, index) => `${index === 0 ? 'M' : 'L'}${x} ${y}`).join(' ');
  const first = coords[0];
  const last = coords.at(-1);
  const area = `${line} L${last.x} ${height} L${first.x} ${height} Z`;
  return { line, area, last };
}

function round(value) {
  return Math.round(value * 100) / 100;
}
