/**
 * Ritmo y utilidades de la vista "en vivo" (ADR 0005, propuesta). Solo ordenan y comparan
 * lecturas que ya llegaron de la API; no deciden nada sobre ellas.
 */

/**
 * Cada cuánto se consultan los datos en vivo. El FDC (criterios de validación) pide que una
 * alerta se vea en la web en 10 s como máximo; consultar cada 5 s deja la otra mitad para la
 * red y el procesamiento. La consulta se pausa sola con la pestaña oculta.
 */
export const LIVE_REFRESH_MS = 5_000;

/** Lecturas que dibujan las mini gráficas: suficientes para ver la tendencia sin ruido. */
export const SPARKLINE_READINGS = 36;

/** Ventana contra la que se compara la última lectura para decir si la variable sube o baja. */
export const TREND_WINDOW_MS = 60_000;

/**
 * Une las lecturas que ya estaban en caché con las nuevas de `GET /telemetry/recent`
 * (pedidas con `after`), sin repetir y conservando solo las `limit` más recientes. Compara
 * por fecha y no por `seq`, porque el contador vuelve a 0 si el nodo se reinicia.
 *
 * @param {{ node_id: string, readings: { ts: string }[] } | undefined} previous
 * @param {{ node_id: string, readings: { ts: string }[] }} page Respuesta de la API.
 * @param {number} limit
 * @returns {{ node_id: string, readings: { ts: string }[] }}
 */
export function mergeRecentReadings(previous, page, limit) {
  const known = previous?.node_id === page.node_id ? previous.readings : [];
  const lastKnownMs = known.length > 0 ? Date.parse(known.at(-1).ts) : -Infinity;
  const fresh = page.readings.filter((reading) => Date.parse(reading.ts) > lastKnownMs);
  return { ...page, readings: [...known, ...fresh].slice(-limit) };
}

/**
 * Cambio de una variable: la última lectura contra la más cercana a `windowMs` antes. Si no
 * hay una tan vieja, contra la primera disponible.
 *
 * @param {{ ts: string }[]} readings En orden cronológico.
 * @param {string} key Variable, p. ej. `soil_moisture_pct`.
 * @param {number} [windowMs=TREND_WINDOW_MS]
 * @returns {{ delta: number, spanMs: number } | null} `null` con menos de dos valores.
 */
export function trendOf(readings, key, windowMs = TREND_WINDOW_MS) {
  const valid = readings.filter((reading) => typeof reading[key] === 'number');
  if (valid.length < 2) return null;
  const last = valid.at(-1);
  const lastMs = Date.parse(last.ts);
  let base = valid[0];
  for (const reading of valid) {
    if (Date.parse(reading.ts) > lastMs - windowMs) break;
    base = reading;
  }
  return { delta: last[key] - base[key], spanMs: lastMs - Date.parse(base.ts) };
}

/**
 * Valores de una variable listos para una mini gráfica. Una lectura de sí/no (la luz) se
 * dibuja como 1 o 0, para que la gráfica muestre cuándo cambió.
 *
 * @param {object[] | undefined} readings
 * @param {string} key
 * @param {number} [count=SPARKLINE_READINGS]
 * @returns {(number | null)[]}
 */
export function seriesOf(readings, key, count = SPARKLINE_READINGS) {
  return (readings ?? []).slice(-count).map((reading) => {
    const value = reading[key];
    if (typeof value === 'boolean') return Number(value);
    return value ?? null;
  });
}
