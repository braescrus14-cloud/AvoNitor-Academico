import { formatDay, formatTime } from '@/lib/format';

const HOUR_MS = 3_600_000;
const DAY_MS = 86_400_000;
/** Paso de las series agrupadas de `GET /telemetry/history` según su `interval`. */
const INTERVAL_MS = { '1h': HOUR_MS, '1d': DAY_MS };
/** Con rangos de más de 36 h el eje muestra días en vez de horas. */
const HOURLY_TICKS_MAX_SPAN_MS = 36 * 3_600_000;
/**
 * [PROVISIONAL] Un salto de más de tres pasos típicos de la serie (lecturas o grupos) es un
 * hueco: se corta la línea en vez de unir los dos lados con una recta que parece un dato.
 */
const GAP_STEPS = 3;
/** [PROVISIONAL] Nunca menos de 2 min, para que la variación normal del envío no corte nada. */
const MIN_GAP_MS = 2 * 60_000;
/**
 * [PROVISIONAL] Con esta cantidad de puntos o menos, cada uno lleva su marca: en una serie
 * escasa los tramos son cortos y sin marcas casi no se ven.
 */
export const SPARSE_POINTS = 60;

/**
 * Paso en ms del `interval` de una serie agrupada (`1h`, `1d`), o `undefined` si no lo trae.
 *
 * @param {string | undefined} interval
 */
export const intervalMs = (interval) => INTERVAL_MS[interval];

/**
 * Salto a partir del cual dos puntos seguidos no se unen: tres pasos, y nunca menos de 2 min.
 * El paso es el del grupo si la serie viene agrupada; si no (lecturas crudas), la mediana de
 * los pasos entre puntos. En una serie agrupada y escasa la mediana sale grande y escondería
 * los huecos, por eso se prefiere el del grupo.
 *
 * @param {number[]} times En ms, en orden.
 * @param {number} [stepMs] Paso conocido de la serie.
 * @returns {number}
 */
export function gapThresholdMs(times, stepMs) {
  if (stepMs) return Math.max(GAP_STEPS * stepMs, MIN_GAP_MS);
  const steps = times
    .slice(1)
    .map((time, index) => time - times[index])
    .sort((a, b) => a - b);
  const median = steps.length === 0 ? 0 : steps[Math.floor(steps.length / 2)];
  return Math.max(GAP_STEPS * median, MIN_GAP_MS);
}

/**
 * Inserta una fila vacía en cada hueco de una serie para que la línea se corte ahí, y dice
 * dónde están los huecos para sombrearlos.
 *
 * @template {{ time: number }} T
 * @param {T[]} rows En orden de `time`.
 * @param {Partial<T>} blank Los campos de la fila vacía (en `null`).
 * @param {number} [stepMs] Paso conocido de la serie (`intervalMs`).
 * @returns {{ rows: T[], gaps: { from: number, to: number }[] }}
 */
export function breakGaps(rows, blank, stepMs) {
  const threshold = gapThresholdMs(
    rows.map((row) => row.time),
    stepMs,
  );
  const out = [];
  const gaps = [];
  rows.forEach((row, index) => {
    const previous = rows[index - 1];
    if (previous && row.time - previous.time > threshold) {
      gaps.push({ from: previous.time, to: row.time });
      out.push({ ...blank, time: (previous.time + row.time) / 2 });
    }
    out.push(row);
  });
  return { rows: out, gaps };
}

/**
 * Parte la serie de cada nodo en tramos sin huecos para la comparación: cada tramo es su
 * propia línea (`nodeId:tramo`), así una línea nunca cruza un hueco de su nodo aunque otro nodo
 * sí tenga datos en ese rato.
 *
 * @param {{ time: number, [nodeId: string]: number | null }[]} rows De `mergeSeries`.
 * @param {string[]} nodeIds
 * @param {number} [stepMs] Paso conocido de las series (`intervalMs`).
 * @returns {{ rows: object[], lines: { nodeId: string, key: string }[] }}
 */
export function splitNodeRuns(rows, nodeIds, stepMs) {
  const lines = [];
  const keyed = rows.map((row) => ({ time: row.time }));
  for (const nodeId of nodeIds) {
    const indexes = rows.flatMap((row, index) => (row[nodeId] === null ? [] : [index]));
    const threshold = gapThresholdMs(
      indexes.map((index) => rows[index].time),
      stepMs,
    );
    let run = -1;
    indexes.forEach((rowIndex, position) => {
      const previous = indexes[position - 1];
      if (previous === undefined || rows[rowIndex].time - rows[previous].time > threshold) {
        run += 1;
        lines.push({ nodeId, key: `${nodeId}:${run}` });
      }
      keyed[rowIndex][`${nodeId}:${run}`] = rows[rowIndex][nodeId];
    });
  }
  return { rows: keyed, lines };
}

/**
 * Marcas del eje de tiempo: en rangos cortos, horas que elige la gráfica; en rangos largos,
 * una por día a la medianoche local, para que la misma fecha no se repita.
 *
 * @param {number} fromMs
 * @param {number} toMs
 * @returns {{ ticks?: number[], format: (value: number) => string }}
 */
export function timeAxis(fromMs, toMs) {
  if (toMs - fromMs <= HOURLY_TICKS_MAX_SPAN_MS) return { format: formatTime };
  const first = new Date(fromMs);
  first.setHours(24, 0, 0, 0);
  const ticks = [];
  for (let day = first.getTime(); day <= toMs; day += DAY_MS) ticks.push(day);
  return { ticks, format: formatDay };
}

/**
 * Filas con dato que no tienen vecino con dato: una línea no las dibuja, así que llevan punto.
 *
 * @param {object[]} rows Con las filas vacías de `breakGaps`.
 * @param {string} key Campo del valor.
 * @returns {Set<number>} Índices en `rows`.
 */
export function isolatedIndexes(rows, key) {
  const has = (index) => rows[index]?.[key] !== null && rows[index]?.[key] !== undefined;
  return new Set(
    rows.flatMap((_, index) => (has(index) && !has(index - 1) && !has(index + 1) ? [index] : [])),
  );
}
