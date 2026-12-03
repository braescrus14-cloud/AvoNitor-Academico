/**
 * Geometría de las gráficas de la consola (series contra el tiempo, en SVG): escalas, rutas
 * y marcas del eje Y. Va aparte de Recharts para que la consola no cargue esa biblioteca.
 */

import { formatNumber } from './format';

/** Separación vertical mínima, para que una serie plana no quede pegada al borde. */
const MIN_SPAN = 1;

/**
 * Rango Y común a varias series, con un pequeño margen arriba y abajo.
 *
 * @param {{ points: { avg: number }[] }[]} series
 * @param {[number, number]} [floor] Valores que siempre deben verse (p. ej. 0 litros).
 * @returns {[number, number]}
 */
export function valueDomain(series, floor) {
  const values = series.flatMap((item) => item.points.map((point) => point.avg));
  if (floor) values.push(...floor);
  if (values.length === 0) return [0, MIN_SPAN];
  const min = Math.min(...values);
  const max = Math.max(...values);
  const pad = Math.max(MIN_SPAN, max - min) * 0.12;
  return [min - (floor && min >= floor[0] ? 0 : pad), max + pad];
}

/**
 * Marcas redondas del eje Y dentro del rango: tres por defecto, más en las gráficas grandes.
 *
 * @param {[number, number]} domain
 * @param {number} [count]
 * @param {number} [minStep] Paso más fino que tiene sentido: 1 para litros sin decimales, y
 *   no 0,05 L cuando todo vale 0.
 * @returns {number[]}
 */
export function valueTicks([min, max], count = 3, minStep = 0) {
  const raw = Math.max((max - min) / (count - 1), minStep);
  const magnitude = 10 ** Math.floor(Math.log10(raw || 1));
  const step = [1, 2, 2.5, 5, 10].map((factor) => factor * magnitude).find((value) => value >= raw);
  const first = Math.ceil(min / step) * step;
  return Array.from({ length: count }, (_, index) => first + index * step).filter(
    (value) => value <= max,
  );
}

/**
 * Decimales con que se escriben las marcas del eje Y: los justos para que dos marcas no se
 * lean igual (con 29,75 · 30 · 30,25 sin decimales salía «30» dos veces).
 *
 * @param {number[]} ticks
 * @returns {number}
 */
export function tickDecimals(ticks) {
  for (let decimals = 0; decimals < 3; decimals += 1) {
    const labels = ticks.map((tick) => tick.toFixed(decimals));
    if (
      new Set(labels).size === ticks.length &&
      ticks.every((tick) => Math.abs(tick - Number(tick.toFixed(decimals))) < 1e-9)
    ) {
      return decimals;
    }
  }
  return 2;
}

/**
 * Rutas SVG (línea y área) de una serie en un lienzo `width` × `height`.
 *
 * @param {{ ts: string, avg: number }[]} points
 * @param {{ from: number, to: number, domain: [number, number], width: number, height: number }} frame
 * @returns {{ line: string, area: string } | null} `null` con menos de dos puntos.
 */
export function seriesPath(points, { from, to, domain, width, height }) {
  const visible = points.filter((point) => {
    const at = Date.parse(point.ts);
    return at >= from && at <= to && typeof point.avg === 'number';
  });
  if (visible.length < 2) return null;
  const x = (at) => ((at - from) / (to - from)) * width;
  const y = (value) => height - ((value - domain[0]) / (domain[1] - domain[0])) * height;
  const coords = visible.map((point) => [x(Date.parse(point.ts)), y(point.avg)]);
  const line = coords
    .map(([px, py], index) => `${index ? 'L' : 'M'}${px.toFixed(1)} ${py.toFixed(1)}`)
    .join(' ');
  const area = `${line} L${coords.at(-1)[0].toFixed(1)} ${height} L${coords[0][0].toFixed(1)} ${height} Z`;
  return { line, area };
}

/**
 * Corta una serie donde faltan datos: entre dos puntos separados por más de `maxGapMs` el nodo
 * estaba desconectado y la gráfica no debe unirlos con una recta que parece una medición.
 *
 * @param {{ ts: string, avg: number }[]} points
 * @param {number} maxGapMs
 * @returns {{ ts: string, avg: number }[][]} Tramos en orden; un tramo de un punto es un
 *   dato aislado (se dibuja como punto).
 */
export function seriesRuns(points, maxGapMs) {
  const runs = [];
  points
    .filter((point) => typeof point.avg === 'number')
    .forEach((point, index, valid) => {
      const gap = index === 0 ? Infinity : Date.parse(point.ts) - Date.parse(valid[index - 1].ts);
      if (gap > maxGapMs) runs.push([]);
      runs.at(-1).push(point);
    });
  return runs;
}

/**
 * Altura (0 = arriba) de un valor en el lienzo.
 *
 * @param {number} value
 * @param {[number, number]} domain
 * @param {number} height
 */
export const yOf = (value, [min, max], height) => height - ((value - min) / (max - min)) * height;

/**
 * Resumen de una serie dentro de la ventana, para la leyenda de las gráficas grandes: mínimo,
 * máximo, promedio, último valor y cuántos puntos hubo. En una serie de 0 y 1 (válvula,
 * recomendación) el promedio es la parte del tiempo o de los análisis en 1.
 *
 * @param {{ ts: string, avg: number }[]} points
 * @param {number} from
 * @param {number} to
 * @returns {{
 *   min: number, max: number, avg: number, first: number, last: number, count: number,
 * } | null}
 *   `null` si la serie no tiene puntos en la ventana.
 */
export function seriesSummary(points, from, to) {
  const values = points
    .filter((point) => {
      const at = Date.parse(point.ts);
      return at >= from && at <= to && typeof point.avg === 'number';
    })
    .map((point) => point.avg);
  if (values.length === 0) return null;
  return {
    min: Math.min(...values),
    max: Math.max(...values),
    avg: values.reduce((sum, value) => sum + value, 0) / values.length,
    first: values[0],
    last: values.at(-1),
    count: values.length,
  };
}

/**
 * Cambio entre el primer y el último punto de la ventana, para `TrendDelta`.
 *
 * @param {{ ts: string, avg: number }[]} points
 * @param {number} from
 * @param {number} to
 * @param {{ first: number, last: number }} summary De `seriesSummary` (no nulo).
 * @returns {{ delta: number, spanMs: number }}
 */
export function windowDelta(points, from, to, summary) {
  const inside = points.filter((point) => {
    const time = Date.parse(point.ts);
    return time >= from && time <= to && typeof point.avg === 'number';
  });
  return {
    delta: summary.last - summary.first,
    spanMs: Date.parse(inside.at(-1).ts) - Date.parse(inside[0].ts),
  };
}

/**
 * Valor de una serie para leer: con `states`, el nombre del estado (≥ 0,5 es el segundo);
 * si no, el número con sus decimales. Sin dato, una raya.
 *
 * @param {number | null} value
 * @param {number} decimals
 * @param {[string, string]} [states]
 * @returns {string}
 */
export function chartValue(value, decimals, states) {
  if (value === null) return '—';
  if (states) return states[value >= 0.5 ? 1 : 0];
  return formatNumber(value, decimals);
}
