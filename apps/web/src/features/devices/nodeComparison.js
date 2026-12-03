/**
 * Lo que muestra la comparación de nodos de la página Nodos para una variable: la fila de cada
 * nodo a la hora que se lee y la mayor diferencia entre ellos. Solo lee las series que ya
 * devolvió la API; no decide nada del riego.
 */
import { seriesSummary, windowDelta } from '@/lib/timeChart';
import { sampleSeries } from '@/lib/timeline';

/**
 * Una fila por nodo: valor a la hora `at`, la última lectura si a esa hora no había dato,
 * mínimo, promedio y máximo de la ventana y cuánto cambió en ella.
 *
 * @param {{ series: { key: string, label: string, tone: string, points: { ts: string, avg: number }[] }[] }} chart
 *   Gráfica de lib/consoleCharts.js.
 * @param {{ from: number, to: number, at: number, gapMs: number }} window
 * @returns {{
 *   key: string, label: string, tone: string,
 *   value: number | null,
 *   lastSeen: { ts: string, avg: number } | null,
 *   summary: ReturnType<typeof seriesSummary>,
 *   trend: { delta: number, spanMs: number } | null,
 * }[]}
 */
export function compareNodes(chart, { from, to, at, gapMs }) {
  return chart.series.map(({ key, label, tone, points }) => {
    const summary = seriesSummary(points, from, to);
    const value = sampleSeries(points, at, 'avg', gapMs);
    // Sin dato a esa hora, la última lectura anterior dice desde cuándo el nodo no envía.
    const lastSeen =
      value === null
        ? (points
            .filter((point) => typeof point.avg === 'number' && Date.parse(point.ts) <= at)
            .at(-1) ?? null)
        : null;
    return {
      key,
      label,
      tone,
      value,
      lastSeen,
      summary,
      trend: summary ? windowDelta(points, from, to, summary) : null,
    };
  });
}

/**
 * El nodo con el valor más alto, el más bajo y cuánto los separa, entre los que tienen dato.
 *
 * @param {{ value: number | null }[]} rows De `compareNodes`.
 * @returns {{ high: object, low: object, difference: number } | null} `null` con menos de dos
 *   nodos con dato.
 */
export function widestGap(rows) {
  const read = rows.filter((row) => row.value !== null);
  if (read.length < 2) return null;
  const sorted = [...read].sort((a, b) => b.value - a.value);
  const [high, low] = [sorted[0], sorted.at(-1)];
  return { high, low, difference: high.value - low.value };
}
