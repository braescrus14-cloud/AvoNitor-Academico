import { useState } from 'react';
import { Link } from 'react-router';

import { useFarmTimeline } from '@/hooks/useFarmTimeline';
import { formatNumber, formatTime } from '@/lib/format';
import { chartValue, seriesSummary, windowDelta } from '@/lib/timeChart';
import { DEFAULT_TREND_RANGE, TREND_RANGES, getRange, sampleSeries } from '@/lib/timeline';

import { Icon } from './Icon';
import { SegmentedControl } from './SegmentedControl';
import { TrendChart } from './TrendChart';
import { TrendDelta } from './TrendDelta';

/**
 * Sección de gráficas de una página (Nodos, ficha del nodo, Riego, Análisis): elige la
 * ventana (1 h, 6 h, 24 h o 7 días), pide los datos de esa ventana y muestra cada gráfica en su
 * propio panel a todo el ancho, con una tarjeta por serie debajo (valor, cambio en la ventana
 * y mínimo, promedio y máximo). Pasar el puntero por una gráfica mueve la misma hora en todas.
 *
 * @param {{
 *   title: string,
 *   description?: string,
 *   charts: (timeline: ReturnType<typeof useFarmTimeline>) => object[],
 * }} props `charts` arma las gráficas (lib/consoleCharts.js) con los datos de la ventana.
 */
export function TrendCard({ title, description, charts }) {
  const [rangeValue, setRangeValue] = useState(DEFAULT_TREND_RANGE);
  const [hoverAt, setHoverAt] = useState(null);
  const range = getRange(rangeValue);
  const timeline = useFarmTimeline(rangeValue);
  const { from, to, gapMs } = timeline;
  const at = hoverAt === null ? to : Math.min(to, Math.max(from, hoverAt));
  const list = timeline.isLoading ? [] : charts(timeline);

  return (
    <section className="trend-section" aria-label={title}>
      <header className="trend-section__head">
        <div className="trend-section__heading">
          <span className="eyebrow">Últimas {range.label} · en vivo</span>
          <h2>{title}</h2>
          <p className="muted">
            {description ??
              'Cada gráfica es una variable; cada color, un nodo. Debajo de cada una, el valor de ahora y cómo se movió en la ventana.'}
          </p>
        </div>
        <div className="trend-section__tools">
          <SegmentedControl
            label="Ventana de las gráficas"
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

      <p className="trend-section__at" aria-live="polite">
        <Icon name="clock" size={14} />
        {hoverAt === null ? (
          <span>
            Valores de <strong>ahora</strong>. Pase el cursor o el dedo por una gráfica (o use las
            flechas) para leer otra hora en todas.
          </span>
        ) : (
          <span>
            Valores a las{' '}
            <strong className="tabular">{formatTime(new Date(at).toISOString())}</strong>
          </span>
        )}
      </p>

      {timeline.isLoading ? (
        <div className="skeleton-group" role="status">
          <span className="visually-hidden">Cargando…</span>
          <div className="skeleton" style={{ height: 360 }} />
          <div className="skeleton" style={{ height: 360 }} />
        </div>
      ) : list.every((chart) => chart.series.length === 0) ? (
        <p className="muted">Aún no hay nodos con lecturas en esta finca.</p>
      ) : (
        list.map((chart) => (
          <TrendPanel
            key={chart.key}
            chart={chart}
            rangeLabel={range.label}
            from={from}
            to={to}
            at={at}
            gapMs={gapMs}
            onSeek={setHoverAt}
            onLeave={() => setHoverAt(null)}
          />
        ))
      )}
    </section>
  );
}

/** Un panel: título y cómo leerla, la gráfica grande y una tarjeta por serie. */
function TrendPanel({ chart, rangeLabel, from, to, at, gapMs, onSeek, onLeave }) {
  const { title, unit, hint, decimals = 1, states } = chart;
  return (
    <article className="card trend-panel">
      <header className="trend-panel__head">
        <h3>
          {title} <small>({unit})</small>
        </h3>
        {hint && <p className="muted">{hint}</p>}
      </header>
      <TrendChart
        chart={chart}
        from={from}
        to={to}
        at={at}
        gapMs={gapMs}
        onSeek={onSeek}
        onLeave={onLeave}
      />
      <ul className="trend-panel__stats">
        {chart.series.map((item) => {
          const summary = seriesSummary(item.points, from, to);
          const value = sampleSeries(item.points, at, 'avg', states ? Infinity : gapMs);
          return (
            <li key={item.key} style={{ '--series': `var(--series-${item.tone})` }}>
              <span className="trend-panel__name">
                <i aria-hidden="true" />
                {item.label}
              </span>
              <strong className="trend-panel__value tabular">
                {chartValue(value, decimals, states)}
                {value !== null && !states && <small> {unit}</small>}
              </strong>
              {!summary ? (
                <p className="muted trend-panel__note">Sin lecturas en las últimas {rangeLabel}.</p>
              ) : chart.summary === 'range' ? (
                <>
                  <TrendDelta
                    trend={windowDelta(item.points, from, to, summary)}
                    decimals={decimals}
                    unit={unit}
                  />
                  <dl className="trend-panel__range">
                    {[
                      ['Mín', summary.min],
                      ['Prom', summary.avg],
                      ['Máx', summary.max],
                    ].map(([label, number]) => (
                      <div key={label}>
                        <dt>{label}</dt>
                        <dd className="tabular">{formatNumber(number, decimals)}</dd>
                      </div>
                    ))}
                  </dl>
                </>
              ) : (
                <p className="muted trend-panel__note">{chart.describe(summary)}</p>
              )}
            </li>
          );
        })}
      </ul>
    </article>
  );
}
