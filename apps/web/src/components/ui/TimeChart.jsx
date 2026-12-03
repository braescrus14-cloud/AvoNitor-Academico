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
import { MAX_GAP_MS, positionOf, sampleSeries, timeTicks } from '@/lib/timeline';

/** Lienzo interno del SVG; se estira al ancho de la tarjeta. */
const WIDTH = 300;
const HEIGHT = 88;
const dayFormat = new Intl.DateTimeFormat('es-CO', { day: 'numeric', month: 'short' });
/**
 * Una etiqueta del eje de tiempo más cerca que esto de un borde (en % del ancho) no cabe
 * centrada: se cortaba («6:00 p. m») o, anclada hacia adentro, pisaba a la vecina. Media
 * etiqueta (~26 px) sobre la gráfica más angosta (~270 px, celular de 390 px) es ~10 %.
 */
const AXIS_EDGE_PCT = 10;

/**
 * Gráfica de la consola sincronizada con la línea de tiempo: una o varias series, una
 * línea vertical en el instante que se está mirando y, encima, el valor de cada serie en
 * ese instante. Tocar la gráfica mueve la línea de tiempo a ese momento.
 *
 * @param {{
 *   title: string,
 *   unit: string,
 *   decimals?: number,
 *   series: { key: string, label: string, tone: string, points: { ts: string, avg: number }[] }[],
 *   from: number,
 *   to: number,
 *   at: number,
 *   onSeek?: (at: number) => void,
 *   floor?: [number, number],
 *   step?: boolean,
 *   states?: [string, string],
 *   showHead?: boolean,
 *   hover?: boolean,
 *   onLeave?: () => void,
 * }} props `tone` elige el color (--series-<tone> o --var-<tone>); `floor` fuerza a mostrar
 *   esos valores (p. ej. 0 litros); `step` dibuja escalones (estados encendido/apagado) y
 *   `states` los nombra («Cerrada», «Abierta»). Con `hover`, la línea sigue al puntero sin
 *   hacer clic y `onLeave` avisa cuando sale; `showHead={false}` quita la cabecera cuando la
 *   tarjeta que la contiene ya muestra los valores.
 */
export function TimeChart({
  title,
  unit,
  decimals = 1,
  series,
  from,
  to,
  at,
  onSeek,
  floor,
  step = false,
  states,
  showHead = true,
  hover = false,
  onLeave,
}) {
  const domain = valueDomain(series, floor);
  const cursor = positionOf(at, from, to) * 100;
  const ticks = timeTicks(from, to);
  const longRange = to - from > 2 * 24 * 3_600_000;

  function seekFromPointer(event) {
    if (!onSeek) return;
    const box = event.currentTarget.getBoundingClientRect();
    onSeek(from + ((event.clientX - box.left) / box.width) * (to - from));
  }

  return (
    <figure className="time-chart">
      {showHead && (
        <figcaption className="time-chart__head">
          <span className="time-chart__title">
            {title} <small>({unit})</small>
          </span>
          <span className="time-chart__values">
            {series.map((item) => {
              const value = sampleSeries(item.points, at);
              return (
                <span key={item.key} style={{ '--series': `var(--series-${item.tone})` }}>
                  <i aria-hidden="true" />
                  {series.length > 1 && `${item.label} `}
                  <strong className="tabular">{chartValue(value, decimals, states)}</strong>
                </span>
              );
            })}
          </span>
        </figcaption>
      )}
      <div
        className="time-chart__plot"
        onPointerDown={(event) => {
          event.currentTarget.setPointerCapture(event.pointerId);
          seekFromPointer(event);
        }}
        onPointerMove={(event) => (hover || event.buttons === 1) && seekFromPointer(event)}
        onPointerLeave={onLeave}
      >
        <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} preserveAspectRatio="none" aria-hidden="true">
          {valueTicks(domain).map((tick) => (
            <line
              key={tick}
              className="time-chart__grid"
              x1="0"
              x2={WIDTH}
              y1={yOf(tick, domain, HEIGHT)}
              y2={yOf(tick, domain, HEIGHT)}
            />
          ))}
          {series.map((item) => {
            // Los escalones (válvula, recomendación) no tienen huecos: cada estado dura hasta el
            // siguiente. Las mediciones sí: sin datos por más de MAX_GAP_MS, la línea se corta.
            const runs = step ? [toSteps(item.points)] : seriesRuns(item.points, MAX_GAP_MS);
            return (
              <g key={item.key} style={{ '--series': `var(--series-${item.tone})` }}>
                {runs.map((run) => {
                  const path = seriesPath(run, { from, to, domain, width: WIDTH, height: HEIGHT });
                  if (!path) return null;
                  return (
                    <g key={run[0].ts}>
                      <path className="time-chart__area" d={path.area} />
                      <path className="time-chart__line" d={path.line} />
                    </g>
                  );
                })}
              </g>
            );
          })}
        </svg>
        {/* Un dato aislado no forma línea: se marca con un punto (en HTML para que sea redondo). */}
        {series.flatMap((item) =>
          step
            ? []
            : seriesRuns(item.points, MAX_GAP_MS)
                .filter((run) => run.length === 1)
                .map(([point]) => ({ point, at: Date.parse(point.ts) }))
                .filter(({ at: pointAt }) => pointAt >= from && pointAt <= to)
                .map(({ point, at: pointAt }) => (
                  <span
                    key={`${item.key}-${point.ts}`}
                    className="time-chart__dot"
                    style={{
                      '--series': `var(--series-${item.tone})`,
                      left: `${positionOf(pointAt, from, to) * 100}%`,
                      top: `${(yOf(point.avg, domain, HEIGHT) / HEIGHT) * 100}%`,
                    }}
                  />
                )),
        )}
        {states ? (
          // Un escalón de 0 y 1 se lee mejor con el nombre de cada estado dentro de la gráfica.
          <span className="time-chart__states" aria-hidden="true">
            <span style={{ top: `${(yOf(1, domain, HEIGHT) / HEIGHT) * 100}%` }}>{states[1]}</span>
            <span style={{ top: `${(yOf(0, domain, HEIGHT) / HEIGHT) * 100}%` }}>{states[0]}</span>
          </span>
        ) : (
          <span className="time-chart__axis-y" aria-hidden="true">
            {valueTicks(domain).map((tick, index, ticks) => (
              <span key={tick} style={{ top: `${(yOf(tick, domain, HEIGHT) / HEIGHT) * 100}%` }}>
                {formatNumber(tick, tickDecimals(ticks))}
              </span>
            ))}
          </span>
        )}
        <span className="time-chart__cursor" style={{ left: `${cursor}%` }} />
      </div>
      <div className="time-chart__axis-x" aria-hidden="true">
        {ticks
          .filter((tick) => (longRange ? tick.major : new Date(tick.at).getHours() % 6 === 0))
          .map((tick) => ({ ...tick, left: positionOf(tick.at, from, to) * 100 }))
          .filter((tick) => tick.left >= AXIS_EDGE_PCT && tick.left <= 100 - AXIS_EDGE_PCT)
          .map((tick) => (
            <span key={tick.at} style={{ left: `${tick.left}%` }}>
              {tick.major ? dayFormat.format(tick.at) : formatTime(new Date(tick.at).toISOString())}
            </span>
          ))}
      </div>
    </figure>
  );
}

/** Convierte una serie en escalones: cada valor se mantiene hasta el siguiente punto. */
function toSteps(points) {
  return points.flatMap((point, index) =>
    index === 0 ? [point] : [{ ts: point.ts, avg: points[index - 1].avg }, point],
  );
}
