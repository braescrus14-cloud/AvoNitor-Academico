const HOUR_MS = 3_600_000;
const DAY_H = 24;

/** Horas de clima que se muestran: las 72 que usa el balance del modelo. */
export const INPUT_WINDOW_H = 3 * DAY_H;

/**
 * Lluvia de una hora que cuenta como «llovió», la misma de `RAIN_EVENT_MM` en
 * `ml/src/avonitor_ml/tasks/irrigation/hourly_features.py`.
 */
export const RAIN_EVENT_MM = 1.0;

/**
 * Ventana de horas terminadas que se pide a `GET /weather/hours`: las últimas 72 hasta la
 * última hora en punto.
 *
 * @param {number} nowMs
 * @returns {{ fromMs: number, toMs: number }}
 */
export function inputWindow(nowMs) {
  const toMs = Math.floor(nowMs / HOUR_MS) * HOUR_MS;
  return { fromMs: toMs - INPUT_WINDOW_H * HOUR_MS, toMs };
}

const sum = (values) => {
  const known = values.filter((value) => value !== null && value !== undefined);
  return known.length === 0 ? null : known.reduce((total, value) => total + value, 0);
};

/**
 * Las variables de clima del modelo que salen de las horas guardadas, sumadas igual que en el
 * entrenamiento (`hourly_features.py`): lluvia y ET0 de 24 y 72 h, el balance de 72 h (lluvia
 * menos ET0) y las horas desde la última hora con lluvia. No decide nada: lo muestra para
 * vigilar lo que recibe el modelo.
 *
 * @param {{ hour: string, precipitation_mm: number | null, et0_mm: number | null }[]} hours
 * @param {number} toMs Fin de la ventana (`inputWindow`).
 * @returns {{
 *   rain24: number | null, rain72: number | null, et024: number | null, et072: number | null,
 *   balance72: number | null, hoursSinceRain: number | null, hoursStored: number,
 * }} `hoursSinceRain` es `null` si no llovió en la ventana.
 */
export function weatherInputs(hours, toMs) {
  const within = (windowH) =>
    hours.filter((item) => toMs - Date.parse(item.hour) < windowH * HOUR_MS);
  const last24 = within(DAY_H);
  const last72 = within(INPUT_WINDOW_H);
  const rain72 = sum(last72.map((item) => item.precipitation_mm));
  const et072 = sum(last72.map((item) => item.et0_mm));
  const rainy = last72
    .filter((item) => (item.precipitation_mm ?? 0) >= RAIN_EVENT_MM)
    .map((item) => Date.parse(item.hour));
  return {
    rain24: sum(last24.map((item) => item.precipitation_mm)),
    rain72,
    et024: sum(last24.map((item) => item.et0_mm)),
    et072,
    balance72: rain72 === null || et072 === null ? null : rain72 - et072,
    hoursSinceRain: rainy.length === 0 ? null : Math.round((toMs - Math.max(...rainy)) / HOUR_MS),
    hoursStored: last72.length,
  };
}

/**
 * Una barra por hora de la ventana, con la lluvia hacia arriba y la ET0 hacia abajo, en
 * proporción a la mayor de cada una. Una hora que no se guardó queda como hueco (`missing`).
 *
 * @param {{ hour: string, precipitation_mm: number | null, et0_mm: number | null,
 *   precipitation_probability_pct?: number | null }[]} hours
 * @param {{ fromMs: number, toMs: number }} window
 * @returns {{
 *   bars: { endMs: number, rainMm: number | null, et0Mm: number | null,
 *           chancePct: number | null, rainPct: number, et0Pct: number, missing: boolean }[],
 *   maxRainMm: number, maxEt0Mm: number,
 * }}
 */
export function hourlyBars(hours, { fromMs, toMs }) {
  const byHour = new Map(hours.map((item) => [Date.parse(item.hour), item]));
  const slots = [];
  for (let endMs = fromMs + HOUR_MS; endMs <= toMs; endMs += HOUR_MS) {
    const item = byHour.get(endMs);
    slots.push({
      endMs,
      rainMm: item?.precipitation_mm ?? null,
      et0Mm: item?.et0_mm ?? null,
      // Solo el pronóstico la trae; en las horas observadas queda en `null`.
      chancePct: item?.precipitation_probability_pct ?? null,
      missing: !item,
    });
  }
  // Un mínimo de escala para que una llovizna de 0,1 mm no se vea como un aguacero.
  const maxRainMm = Math.max(1, ...slots.map((slot) => slot.rainMm ?? 0));
  const maxEt0Mm = Math.max(0.5, ...slots.map((slot) => slot.et0Mm ?? 0));
  return {
    bars: slots.map((slot) => ({
      ...slot,
      rainPct: ((slot.rainMm ?? 0) / maxRainMm) * 100,
      et0Pct: ((slot.et0Mm ?? 0) / maxEt0Mm) * 100,
    })),
    maxRainMm,
    maxEt0Mm,
  };
}
