import { useState } from 'react';
import { Link } from 'react-router';

import { Icon } from '@/components/ui/Icon';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { TrendChart } from '@/components/ui/TrendChart';
import { TrendDelta } from '@/components/ui/TrendDelta';
import { useFarmTimeline } from '@/hooks/useFarmTimeline';
import { humidityChart, soilChart, temperatureChart } from '@/lib/consoleCharts';
import { formatNumber, formatTime } from '@/lib/format';
import { DEFAULT_TREND_RANGE, TREND_RANGES, getRange } from '@/lib/timeline';
import { getVariable } from '@/lib/variables';

import { compareNodes, widestGap } from '../nodeComparison';

/** Variables que se comparan, con el nombre corto y el ícono de lib/variables.js. */
const COMPARED = [
  { value: 'soil', variable: 'soil_moisture_pct', build: soilChart },
  { value: 'temp', variable: 'air_temperature_c', build: temperatureChart },
  { value: 'humidity', variable: 'air_humidity_pct', build: humidityChart },
].map((item) => ({
  ...item,
  label: getVariable(item.variable).shortLabel,
  icon: getVariable(item.variable).icon,
}));

const timeOf = (ms) => formatTime(new Date(ms).toISOString());

/**
 * Comparación de los nodos (Nodos, docs/diseno/pantallas.md sección 6): una variable a la vez,
 * elegida arriba. Una frase con la mayor diferencia entre nodos, una tabla que hace de leyenda
 * (valor, cambio en la ventana, mínimo, promedio y máximo de cada nodo) y la gráfica grande.
 * Pasar el puntero, el dedo o las flechas por la gráfica cambia la hora de la frase y la tabla.
 */
export function NodeComparison() {
  const [rangeValue, setRangeValue] = useState(DEFAULT_TREND_RANGE);
  const [compared, setCompared] = useState(COMPARED[0].value);
  const [hoverAt, setHoverAt] = useState(null);
  const range = getRange(rangeValue);
  const timeline = useFarmTimeline(rangeValue);
  const { from, to, gapMs } = timeline;
  const at = hoverAt === null ? to : Math.min(to, Math.max(from, hoverAt));
  const chart = COMPARED.find((item) => item.value === compared).build(timeline);
  const rows = compareNodes(chart, { from, to, at, gapMs });
  const empty = rows.every((row) => !row.summary);

  return (
    <section className="trend-section node-compare" aria-label="Comparación de los nodos">
      <header className="trend-section__head">
        <div className="trend-section__heading">
          <span className="eyebrow">Últimas {range.label} · en vivo</span>
          <h2>Comparación de los nodos</h2>
          <p className="muted">
            Elija qué comparar. Cada nodo tiene su color, el mismo en la tabla y en la gráfica.
          </p>
        </div>
        <div className="trend-section__tools">
          <SegmentedControl
            label="Ventana de la comparación"
            options={TREND_RANGES.map(({ value, label }) => ({ value, label }))}
            value={rangeValue}
            onChange={(value) => {
              setRangeValue(value);
              setHoverAt(null);
            }}
          />
          <Link to="/" className="link-action">
            Reproducir en la finca <Icon name="arrowRight" size={16} />
          </Link>
        </div>
      </header>

      <article className="card node-compare__card">
        <SegmentedControl
          label="Variable que se compara"
          options={COMPARED.map(({ value, label, icon }) => ({ value, label, icon }))}
          value={compared}
          onChange={setCompared}
        />

        {timeline.isLoading ? (
          <div className="skeleton" role="status" style={{ height: 420 }}>
            <span className="visually-hidden">Cargando…</span>
          </div>
        ) : empty ? (
          <p className="muted">Aún no hay lecturas de los nodos en las últimas {range.label}.</p>
        ) : (
          <>
            <header className="node-compare__head">
              <h3>
                {chart.title} <small>({chart.unit})</small>
              </h3>
              <Verdict rows={rows} chart={chart} at={hoverAt === null ? null : at} />
            </header>
            <ComparisonTable
              rows={rows}
              chart={chart}
              rangeLabel={range.label}
              at={hoverAt === null ? null : at}
            />
            <TrendChart
              chart={chart}
              from={from}
              to={to}
              at={at}
              gapMs={gapMs}
              onSeek={setHoverAt}
              onLeave={() => setHoverAt(null)}
            />
            <p className="node-compare__help muted">
              <Icon name="clock" size={14} /> {chart.hint} Pase el cursor o el dedo por la gráfica
              (o use las flechas) para leer otra hora.
            </p>
          </>
        )}
      </article>
    </section>
  );
}

/** La mayor diferencia entre nodos a la hora que se lee, en una frase. */
function Verdict({ rows, chart, at }) {
  if (rows.length < 2) return null;
  const when = at === null ? 'Ahora' : `A las ${timeOf(at)}`;
  const gap = widestGap(rows);
  const read = rows.filter((row) => row.value !== null);
  let text;
  if (gap && gap.difference < 10 ** -chart.decimals / 2) {
    text = <>{when}, los nodos marcan lo mismo.</>;
  } else if (gap) {
    text = (
      <>
        {when}, <strong>{gap.high.label}</strong> está{' '}
        <strong className="tabular">
          {formatNumber(gap.difference, chart.decimals)} {chart.unit}
        </strong>{' '}
        por encima de <strong>{gap.low.label}</strong>
        {rows.length > 2 ? ', la mayor diferencia entre nodos.' : '.'}
      </>
    );
  } else if (read.length === 1) {
    text = (
      <>
        {when}, solo <strong>{read[0].label}</strong> tiene lectura.
      </>
    );
  } else {
    text = <>{when}, ningún nodo tiene lectura.</>;
  }
  return (
    <p className="node-compare__verdict" aria-live="polite">
      {text}
    </p>
  );
}

/** Tabla de la comparación: hace de leyenda de la gráfica y da los números de cada nodo. */
function ComparisonTable({ rows, chart, rangeLabel, at }) {
  const { unit, decimals } = chart;
  const show = (value) => formatNumber(value, decimals);
  const nowLabel = at === null ? 'Ahora' : `A las ${timeOf(at)}`;
  return (
    <table className="node-compare__table">
      <caption className="visually-hidden">
        {chart.title} de cada nodo en las últimas {rangeLabel}, en {unit}
      </caption>
      <thead>
        <tr>
          <th scope="col">Nodo</th>
          <th scope="col">{nowLabel}</th>
          <th scope="col">Cambio</th>
          <th scope="col">Mín</th>
          <th scope="col">Prom</th>
          <th scope="col">Máx</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.key} style={{ '--series': `var(--series-${row.tone})` }}>
            <th scope="row">
              <span className="node-compare__swatch" aria-hidden="true" />
              {row.label}
            </th>
            <td data-label={nowLabel} className="node-compare__now">
              {row.value !== null ? (
                <strong className="tabular">
                  {show(row.value)} <small>{unit}</small>
                </strong>
              ) : (
                <span className="muted">
                  Sin dato
                  {row.lastSeen && (
                    <small className="tabular">
                      {' '}
                      · {show(row.lastSeen.avg)} {unit} a las {formatTime(row.lastSeen.ts)}
                    </small>
                  )}
                </span>
              )}
            </td>
            {row.summary ? (
              <>
                <td data-label="Cambio">
                  <TrendDelta trend={row.trend} decimals={decimals} unit={unit} />
                </td>
                <td data-label="Mín" className="tabular">
                  {show(row.summary.min)}
                </td>
                <td data-label="Prom" className="tabular">
                  {show(row.summary.avg)}
                </td>
                <td data-label="Máx" className="tabular">
                  {show(row.summary.max)}
                </td>
              </>
            ) : (
              <td colSpan={4} className="muted node-compare__none">
                Sin lecturas en las últimas {rangeLabel}.
              </td>
            )}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
