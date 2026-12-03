/**
 * Geometría de la gráfica de «Qué mide» (`components/VariableChart.jsx`): una columna por
 * hora del día, las franjas de noche y el resumen del periodo. Va aparte para probarla sin
 * pintar nada.
 */

export const HOUR_MS = 3_600_000;
/**
 * Santander está cerca del ecuador: el sol sale y se pone hacia las 6 todo el año. Las
 * franjas de noche solo dan contexto (la luz cae a cero, la temperatura baja).
 */
export const NIGHT_START_HOUR = 18;
export const NIGHT_END_HOUR = 6;

/**
 * Puntos de la ventana con su tiempo leído, en orden.
 *
 * @param {{ ts: string, avg: number }[]} points
 * @param {number} from
 * @param {number} to
 * @returns {{ at: number, value: number }[]}
 */
export function pointsInWindow(points, from, to) {
  return points
    .map((point) => ({ at: Date.parse(point.ts), value: point.avg }))
    .filter(({ at, value }) => at >= from && at < to && typeof value === 'number')
    .sort((a, b) => a.at - b.at);
}

/**
 * Mínimo, promedio y máximo del periodo, y cuándo ocurrieron el mínimo y el máximo.
 *
 * @param {{ at: number, value: number }[]} points
 * @returns {{ min: number, minAt: number, max: number, maxAt: number, avg: number } | null}
 */
export function windowStats(points) {
  if (points.length === 0) return null;
  let low = points[0];
  let high = points[0];
  let sum = 0;
  for (const point of points) {
    if (point.value < low.value) low = point;
    if (point.value > high.value) high = point;
    sum += point.value;
  }
  return {
    min: low.value,
    minAt: low.at,
    max: high.value,
    maxAt: high.at,
    avg: sum / points.length,
  };
}

/** Aire sobre la columna más alta, para que quepa su etiqueta. */
const HEADROOM = 1.08;
/** Marcas del eje Y, a lo sumo, sin contar la base. */
const MAX_TICKS = 4;

/**
 * Escala Y de columnas que nacen en `baseline`: un techo redondo y sus marcas.
 *
 * @param {number} max Valor más alto del periodo.
 * @param {number} baseline Donde nacen las columnas.
 * @returns {{ ceiling: number, ticks: number[] }} `ticks` incluye la base y el techo.
 */
export function columnScale(max, baseline) {
  const span = Math.max(max - baseline, 1) * HEADROOM;
  const magnitude = 10 ** Math.floor(Math.log10(span / MAX_TICKS));
  const step = [1, 2, 2.5, 5, 10]
    .map((factor) => factor * magnitude)
    .find((value) => value >= span / MAX_TICKS);
  const count = Math.ceil(span / step);
  const ticks = Array.from({ length: count + 1 }, (_, index) => baseline + index * step);
  return { ceiling: ticks.at(-1), ticks };
}

/**
 * Tramos de noche (de 18:00 a 6:00, hora local) que caen dentro de la ventana.
 *
 * @param {number} from
 * @param {number} to
 * @returns {{ start: number, end: number }[]}
 */
export function nightBands(from, to) {
  const bands = [];
  const day = new Date(from);
  day.setHours(0, 0, 0, 0);
  // Se empieza un día antes: la noche que cruza la medianoche puede empezar antes de `from`.
  day.setDate(day.getDate() - 1);
  while (day.getTime() < to) {
    const start = new Date(day);
    start.setHours(NIGHT_START_HOUR);
    const end = new Date(day);
    end.setDate(end.getDate() + 1);
    end.setHours(NIGHT_END_HOUR);
    const clipped = {
      start: Math.max(start.getTime(), from),
      end: Math.min(end.getTime(), to),
    };
    if (clipped.end > clipped.start) bands.push(clipped);
    day.setDate(day.getDate() + 1);
  }
  return bands;
}
