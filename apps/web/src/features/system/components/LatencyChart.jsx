import { formatDateTime } from '@/lib/format';

import { latencyBars, shortLatency } from '../weatherChecks';

/**
 * Latencia de las últimas consultas al servicio climático como barras, de la más vieja a la
 * más nueva, con su valor encima. Una falla se pinta de rojo y a toda altura; cada barra dice
 * su hora y su resultado al pasar el puntero o al leerla con un lector de pantalla.
 *
 * @param {{ checks: { at: string, status: 'ok' | 'error', latency_ms: number | null }[] }} props
 */
export function LatencyChart({ checks }) {
  const bars = latencyBars(checks);
  return (
    <figure className="latency-chart">
      <div className="latency-chart__plot">
        <ol className="latency-chart__bars">
          {bars.map((bar, index) => {
            const text = `${formatDateTime(bar.at)}: ${
              bar.status === 'ok' ? `${bar.latencyMs} ms` : 'falló'
            }`;
            return (
              <li key={`${bar.at}-${index}`} className="latency-chart__slot" title={text}>
                <span className="latency-chart__value tabular" aria-hidden="true">
                  {bar.status === 'ok' ? shortLatency(bar.latencyMs) : 'Falla'}
                </span>
                <span
                  className={`latency-chart__bar latency-chart__bar--${bar.status}`}
                  style={{ height: `${bar.heightPct}%` }}
                />
                <span className="visually-hidden">{text}</span>
              </li>
            );
          })}
        </ol>
      </div>
      <figcaption className="latency-chart__caption muted">
        <span>Más vieja</span>
        <span>Latencia de las últimas {bars.length} consultas</span>
        <span>Más nueva</span>
      </figcaption>
    </figure>
  );
}
