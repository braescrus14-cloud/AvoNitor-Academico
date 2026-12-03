/**
 * Resumen de las últimas consultas al servicio climático (`checks` de
 * `GET /system/weather-service`, de la más nueva a la más vieja) para dibujarlas.
 */

/**
 * Latencia típica (la mediana: una consulta muy lenta no la arrastra, como sí a la media) y
 * máxima de las consultas que respondieron, y cuántas fallaron.
 *
 * @param {{ status: 'ok' | 'error', latency_ms: number | null }[]} checks
 * @returns {{ medianMs: number | null, maxMs: number | null, failures: number }}
 */
export function latencyStats(checks) {
  const latencies = checks
    .filter((check) => check.status === 'ok' && check.latency_ms !== null)
    .map((check) => check.latency_ms);
  const failures = checks.filter((check) => check.status === 'error').length;
  if (latencies.length === 0) return { medianMs: null, maxMs: null, failures };
  const sorted = [...latencies].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  const medianMs =
    sorted.length % 2 === 1
      ? sorted[middle]
      : Math.round((sorted[middle - 1] + sorted[middle]) / 2);
  return { medianMs, maxMs: sorted.at(-1), failures };
}

/**
 * Barras del gráfico, de la consulta más vieja a la más nueva: la altura es la latencia
 * sobre la mayor; una falla ocupa toda la altura para que se vea.
 *
 * @param {{ at: string, status: 'ok' | 'error', latency_ms: number | null }[]} checks
 * @returns {{ at: string, status: string, latencyMs: number | null, heightPct: number }[]}
 */
export function latencyBars(checks) {
  const { maxMs } = latencyStats(checks);
  return [...checks].reverse().map((check) => ({
    at: check.at,
    status: check.status,
    latencyMs: check.latency_ms,
    heightPct:
      check.status === 'error' || !maxMs ? 100 : Math.max(4, (check.latency_ms / maxMs) * 100),
  }));
}

/**
 * Latencia corta para la etiqueta de una barra: «480 ms» o, desde un segundo, «11,3 s».
 *
 * @param {number} ms
 */
export const shortLatency = (ms) =>
  ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1).replace('.', ',')} s`;
