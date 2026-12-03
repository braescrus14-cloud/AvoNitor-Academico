import { useState } from 'react';

import { formatDateTime, formatDay, formatNumber } from '@/lib/format';

const HOUR_MS = 3_600_000;

/** Lluvia y ET0 de una hora en texto, para el lector y el puntero; en el pronóstico, también
 * la probabilidad de lluvia. */
const describe = (bar) => {
  const at = formatDateTime(new Date(bar.endMs).toISOString());
  if (bar.missing) return `${at}: sin dato guardado`;
  const chance = bar.chancePct === null ? '' : `, probabilidad ${formatNumber(bar.chancePct)} %`;
  return `${at}: lluvia ${formatNumber(bar.rainMm ?? 0, 1)} mm${chance}, ET0 ${formatNumber(
    bar.et0Mm ?? 0,
    2,
  )} mm`;
};

/**
 * Lluvia (hacia arriba) y evapotranspiración ET0 (hacia abajo) de cada hora de la ventana:
 * lo que entra y lo que sale del suelo. Una hora sin dato queda rayada. Al pasar el puntero o
 * con el teclado, la lectura de arriba dice esa hora; sin puntero dice la última. Las marcas
 * de abajo son las medianoches de la hora de Colombia.
 *
 * @param {{
 *   bars: { endMs: number, rainMm: number | null, et0Mm: number | null,
 *           chancePct: number | null, rainPct: number, et0Pct: number, missing: boolean }[],
 *   maxRainMm: number,
 *   maxEt0Mm: number,
 * }} props La forma de `hourlyBars` (weatherInputs.js).
 */
export function WeatherBalanceChart({ bars, maxRainMm, maxEt0Mm }) {
  const [active, setActive] = useState(null);
  const shown = bars[active ?? bars.length - 1];
  const midnights = bars
    .map((bar, index) => ({ index, endMs: bar.endMs }))
    .filter(({ endMs }) => new Date(endMs - HOUR_MS).getHours() === 23);

  return (
    <figure className="balance-chart">
      <p className="balance-chart__readout" aria-live="polite">
        {shown && describe(shown)}
      </p>
      <div className="balance-chart__plot" onPointerLeave={() => setActive(null)}>
        <span className="balance-chart__scale balance-chart__scale--rain tabular">
          {formatNumber(maxRainMm, 1)} mm
        </span>
        <span className="balance-chart__scale balance-chart__scale--et0 tabular">
          {formatNumber(maxEt0Mm, 2)} mm
        </span>
        <ol className="balance-chart__bars">
          {bars.map((bar, index) => (
            <li
              key={bar.endMs}
              className={[
                'balance-chart__slot',
                bar.missing && 'is-missing',
                index === active && 'is-active',
              ]
                .filter(Boolean)
                .join(' ')}
              tabIndex={0}
              title={describe(bar)}
              onPointerEnter={() => setActive(index)}
              onFocus={() => setActive(index)}
              onBlur={() => setActive(null)}
            >
              <span className="balance-chart__half balance-chart__half--rain">
                <span className="balance-chart__bar" style={{ height: `${bar.rainPct}%` }} />
              </span>
              <span className="balance-chart__half balance-chart__half--et0">
                <span className="balance-chart__bar" style={{ height: `${bar.et0Pct}%` }} />
              </span>
              <span className="visually-hidden">{describe(bar)}</span>
            </li>
          ))}
        </ol>
        {midnights.map(({ index, endMs }) => (
          <span
            key={endMs}
            className="balance-chart__day"
            style={{ left: `calc(48px + (100% - 48px) * ${index / bars.length})` }}
            aria-hidden="true"
          >
            {formatDay(endMs)}
          </span>
        ))}
      </div>
      <figcaption className="balance-chart__legend">
        <span>
          <i className="balance-chart__key balance-chart__key--rain" /> Lluvia por hora
        </span>
        <span>
          <i className="balance-chart__key balance-chart__key--et0" /> ET0: agua que pierde el suelo
        </span>
        <span>
          <i className="balance-chart__key balance-chart__key--missing" /> Hora sin dato
        </span>
      </figcaption>
    </figure>
  );
}
