import { formatNumber, formatTime } from '@/lib/format';
import {
  chartValue,
  seriesPath,
  seriesRuns,
  tickDecimals,
  valueDomain,
  valueTicks,
  yOf,
} from '@/lib/timeChart';
import { positionOf, sampleSeries, trendTicks } from '@/lib/timeline';

/** Lienzo interno del SVG; se estira al tamaño del panel (las líneas no se deforman). */
const WIDTH = 1000;
const HEIGHT = 300;
/** Marcas del eje Y en una gráfica grande: cinco se leen sin amontonarse. */
const Y_TICKS = 5;
/** Pasos del cursor con el teclado: la ventana se recorre en 48 toques. */
const KEY_STEPS = 48;
/** Pasado este punto (en % del ancho) la lectura del cursor se abre hacia la izquierda. */
const FLIP_PCT = 58;
/**
 * Una etiqueta del eje de tiempo más cerca que esto de un borde (en % del ancho) no cabe
 * centrada: se cortaba o pisaba a la vecina.
 */
const AXIS_EDGE_PCT = 5;
const dayFormat = new Intl.DateTimeFormat('es-CO', { day: 'numeric', month: 'short' });

/**
 * Gráfica grande de las páginas: una línea por serie en la ventana, con eje Y de cinco marcas,
 * eje de tiempo y, al pasar el puntero, el dedo o las flechas, una línea vertical con la
 * lectura de cada serie en esa hora. Sin cursor, el último punto de cada serie late: es el
 * valor de ahora. Entre dos puntos separados por más de `gapMs` la línea se corta, porque el
 * nodo no envió nada.
 *
 * @param {{
 *   chart: object,
 *   from: number,
 *   to: number,
 *   at: number,
 *   gapMs: number,
 *   onSeek: (at: number) => void,
 *   onLeave: () => void,
 * }} props `chart` con la forma de lib/consoleCharts.js. `at` igual a `to` es «ahora».
 */
export function TrendChart({ chart, from, to, at, gapMs, onSeek, onLeave }) {
  const { title, unit, decimals = 1, floor, step = false, states } = chart;
  const series = chart.series.map((item) => ({
    ...item,
    points: item.points.filter((point) => {
      const time = Date.parse(point.ts);
      return time >= from && time <= to && typeof point.avg === 'number';
    }),
  }));
  // Las marcas no bajan de la resolución con que se escribe la variable (1 L, 0,1 °C); si el
  // rango es más angosto que eso, se abre hacia arriba para que quepan.
  const resolution = 10 ** -decimals;
  const [low, high] = valueDomain(series, floor);
  const domain = [low, Math.max(high, low + (Y_TICKS - 1) * resolution)];
  const ticks = valueTicks(domain, Y_TICKS, resolution);
  const yPct = (value) => (yOf(value, domain, HEIGHT) / HEIGHT) * 100;
  const seeking = at < to;
  const cursorPct = positionOf(at, from, to) * 100;
  const readings = series.map((item) => ({
    ...item,
    value: sampleSeries(item.points, at, 'avg', step ? Infinity : gapMs),
  }));

  function seekFromPointer(event) {
    const box = event.currentTarget.getBoundingClientRect();
    onSeek(from + ((event.clientX - box.left) / box.width) * (to - from));
  }

  function seekFromKey(event) {
    const stepMs = (to - from) / KEY_STEPS;
    const moves = {
      ArrowLeft: Math.max(from, at - stepMs),
      ArrowRight: at + stepMs,
      Home: from,
      End: to,
    };
    if (event.key === 'Escape') onLeave();
    if (!(event.key in moves)) return;
    event.preventDefault();
    if (moves[event.key] >= to) onLeave();
    else onSeek(moves[event.key]);
  }

  return (
    <figure
      className={`trend-chart${states ? ' trend-chart--states' : ''}`}
      aria-label={`${title} (${unit})`}
    >
      <div
        className="trend-chart__plot"
        role="slider"
        tabIndex={0}
        aria-label={`Hora que se lee en la gráfica de ${title.toLowerCase()}`}
        aria-valuemin={from}
        aria-valuemax={to}
        aria-valuenow={at}
        aria-valuetext={seeking ? formatTime(new Date(at).toISOString()) : 'Ahora'}
        onPointerMove={seekFromPointer}
        onPointerDown={seekFromPointer}
        // Con el dedo, la lectura queda hasta tocar otra parte (el blur); con el ratón, se va al salir.
        onPointerLeave={(event) => event.pointerType === 'mouse' && onLeave()}
        onKeyDown={seekFromKey}
        onBlur={onLeave}
      >
        <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} preserveAspectRatio="none" aria-hidden="true">
          {(states ? [0, 1] : ticks).map((tick) => (
            <line
              key={tick}
              className="trend-chart__grid"
              x1="0"
              x2={WIDTH}
              y1={yOf(tick, domain, HEIGHT)}
              y2={yOf(tick, domain, HEIGHT)}
            />
          ))}
          {series.map((item) => {
            const runs = step ? [toSteps(item.points, to)] : seriesRuns(item.points, gapMs);
            return (
              <g key={item.key} style={{ '--series': `var(--series-${item.tone})` }}>
                {runs.map((run) => {
                  const path = seriesPath(run, { from, to, domain, width: WIDTH, height: HEIGHT });
                  if (!path) return null;
                  return (
                    <g key={run[0].ts}>
                      {/* Con varias series las áreas se tapan entre sí: solo la de una. */}
                      {series.length === 1 && <path className="trend-chart__area" d={path.area} />}
                      <path className="trend-chart__line" d={path.line} />
                    </g>
                  );
                })}
              </g>
            );
          })}
        </svg>

        {series.flatMap((item) =>
          step
            ? []
            : seriesRuns(item.points, gapMs)
                .filter((run) => run.length === 1)
                .map(([point]) => (
                  <span
                    key={`${item.key}-${point.ts}`}
                    className="trend-chart__dot"
                    style={{
                      '--series': `var(--series-${item.tone})`,
                      left: `${positionOf(Date.parse(point.ts), from, to) * 100}%`,
                      top: `${yPct(point.avg)}%`,
                    }}
                  />
                )),
        )}

        {!seeking &&
          series.map((item) => {
            const last = item.points.at(-1);
            if (!last || to - Date.parse(last.ts) > gapMs) return null;
            return (
              <span
                key={item.key}
                className="trend-chart__live"
                style={{
                  '--series': `var(--series-${item.tone})`,
                  left: `${positionOf(Date.parse(last.ts), from, to) * 100}%`,
                  top: `${yPct(last.avg)}%`,
                }}
              />
            );
          })}

        <span className="trend-chart__axis-y" aria-hidden="true">
          {states
            ? [1, 0].map((value) => (
                <span key={value} style={{ top: `${yPct(value)}%` }}>
                  {states[value]}
                </span>
              ))
            : ticks.map((tick) => (
                <span key={tick} style={{ top: `${yPct(tick)}%` }}>
                  {formatNumber(tick, tickDecimals(ticks))}
                </span>
              ))}
        </span>

        {seeking && (
          <>
            <span className="trend-chart__cursor" style={{ left: `${cursorPct}%` }} />
            {readings.map(
              (item) =>
                item.value !== null && (
                  <span
                    key={item.key}
                    className="trend-chart__mark"
                    style={{
                      '--series': `var(--series-${item.tone})`,
                      left: `${cursorPct}%`,
                      top: `${yPct(item.value)}%`,
                    }}
                  />
                ),
            )}
            <div
              className={`trend-chart__readout${cursorPct > FLIP_PCT ? ' trend-chart__readout--left' : ''}`}
              style={{ left: `${cursorPct}%` }}
              aria-hidden="true"
            >
              <strong className="tabular">{formatTime(new Date(at).toISOString())}</strong>
              {readings.map((item) => (
                <span key={item.key} style={{ '--series': `var(--series-${item.tone})` }}>
                  <i />
                  {item.label}
                  <b className="tabular">
                    {chartValue(item.value, decimals, states)}
                    {item.value !== null && !states && ` ${unit}`}
                  </b>
                </span>
              ))}
            </div>
          </>
        )}
      </div>

      <div className="trend-chart__axis-x" aria-hidden="true">
        {trendTicks(from, to)
          .map((tick) => ({ ...tick, left: positionOf(tick.at, from, to) * 100 }))
          .filter((tick) => tick.left >= AXIS_EDGE_PCT && tick.left <= 100 - AXIS_EDGE_PCT)
          .map((tick, index) => (
            // En el celular caben la mitad: las de índice impar se esconden (ui-trends.css).
            <span
              key={tick.at}
              className={index % 2 ? 'trend-chart__tick--alt' : undefined}
              style={{ left: `${tick.left}%` }}
            >
              {tick.major ? dayFormat.format(tick.at) : formatTime(new Date(tick.at).toISOString())}
            </span>
          ))}
      </div>
    </figure>
  );
}

/**
 * Convierte una serie en escalones: cada valor se mantiene hasta el siguiente punto, y el
 * último hasta el final de la ventana (la válvula sigue como quedó).
 */
function toSteps(points, to) {
  if (points.length === 0) return points;
  const steps = points.flatMap((point, index) =>
    index === 0 ? [point] : [{ ts: point.ts, avg: points[index - 1].avg }, point],
  );
  return [...steps, { ts: new Date(to).toISOString(), avg: points.at(-1).avg }];
}
