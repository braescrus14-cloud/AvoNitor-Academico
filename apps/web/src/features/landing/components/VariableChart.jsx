import { motion, useReducedMotion } from 'motion/react';
import { useState } from 'react';

import { Icon } from '@/components/ui/Icon';
import { formatDay, formatNumber } from '@/lib/format';
import { valueDomain, valueTicks } from '@/lib/timeChart';

import { columnScale, HOUR_MS, nightBands } from '../dayChart';

/** Marcas del eje X: cada 6 h en un día; cada semana en un mes. */
const DAY_TICK_HOURS = 6;
const MONTH_TICK_MS = 7 * 24 * HOUR_MS;
/** Una franja de noche más angosta que esto no lleva rótulo: no cabe. */
const NIGHT_LABEL_MIN_MS = 4 * HOUR_MS;
const hourFormat = new Intl.DateTimeFormat('es-CO', { hour: 'numeric' });
const timeFormat = new Intl.DateTimeFormat('es-CO', { hour: 'numeric', minute: '2-digit' });

/**
 * Marcas del eje X en horas redondas del reloj local (0, 6, 12, 18) o cada semana hacia
 * atrás desde hoy, sin la del borde derecho, que no cabría.
 */
function axisTicks(from, to, manual) {
  const ticks = [];
  if (manual) {
    for (let at = to - MONTH_TICK_MS; at > from; at -= MONTH_TICK_MS) ticks.unshift(at);
    return ticks;
  }
  const first = new Date(from);
  first.setMinutes(0, 0, 0);
  while (first.getTime() < from || first.getHours() % DAY_TICK_HOURS) {
    first.setHours(first.getHours() + 1);
  }
  for (let at = first.getTime(); at < to; at += DAY_TICK_HOURS * HOUR_MS) ticks.push(at);
  return ticks;
}

/**
 * Gráfica grande de «Qué mide». Para un sensor, una columna por hora del último día: la de
 * la hora en curso resalta, el mínimo y el máximo llevan su cifra y las franjas oscuras son
 * la noche. Para un registro manual (pH), un punto por registro del último mes. Al pasar
 * el puntero, cada marca dice su hora y su cifra. Las columnas crecen al aparecer y al
 * cambiar de nodo. El dibujo se oculta al lector de pantalla: el pie lo resume en texto.
 *
 * @param {{
 *   tone: string,
 *   unit: string,
 *   decimals: number,
 *   from: number,
 *   to: number,
 *   points: { at: number, value: number }[],
 *   stats: ReturnType<typeof import('../dayChart').windowStats>,
 *   manual?: boolean,
 *   baseline?: number,
 *   nodeName: string,
 * }} props `tone` elige el color de la variable (--var-<tone>); `baseline` es donde nacen
 *   las columnas; `points` son los del nodo elegido dentro de la ventana
 *   (`pointsInWindow`) y `stats`, su resumen (`windowStats`).
 */
export function VariableChart({
  tone,
  unit,
  decimals,
  from,
  to,
  points,
  stats,
  manual = false,
  baseline = 0,
  nodeName,
}) {
  const reduceMotion = useReducedMotion();
  const [hovered, setHovered] = useState(null);
  const format = (value) => formatNumber(value, decimals);
  const when = (at) => (manual ? formatDay(at) : timeFormat.format(at));

  const scale = manual ? null : columnScale(stats?.max ?? baseline, baseline);
  const domain = manual
    ? valueDomain([{ points: points.map((point) => ({ avg: point.value })) }])
    : [baseline, scale.ceiling];
  const ticks = manual ? valueTicks(domain) : scale.ticks;
  const xPct = (at) => ((at - from) / (to - from)) * 100;
  const yPct = (value) =>
    Math.max(0, Math.min(100, ((value - domain[0]) / (domain[1] - domain[0])) * 100));
  const slotPct = (HOUR_MS / (to - from)) * 100;
  const lastIndex = points.length - 1;
  // Cifras sueltas solo donde cuentan: el mínimo y el máximo, o el último registro.
  const labeledAt = manual ? [points.at(-1)?.at] : [stats?.minAt, stats?.maxAt];
  const active = hovered === null ? null : points[hovered];

  return (
    <figure
      className={manual ? 'day-chart day-chart--manual' : 'day-chart'}
      style={{ '--tone': `var(--var-${tone})` }}
    >
      <div className="day-chart__frame" aria-hidden="true">
        <div className="day-chart__axis-y">
          {ticks.map((tick) => (
            <span key={tick} style={{ bottom: `${yPct(tick)}%` }}>
              {formatNumber(tick, Math.abs(tick) < 10 && tick % 1 ? 1 : 0)}
            </span>
          ))}
        </div>

        <div className="day-chart__plot" onPointerLeave={() => setHovered(null)}>
          {!manual &&
            nightBands(from, to).map((band) => (
              <span
                key={band.start}
                className="day-chart__night"
                style={{
                  left: `${xPct(band.start)}%`,
                  width: `${xPct(band.end) - xPct(band.start)}%`,
                }}
              >
                {band.end - band.start >= NIGHT_LABEL_MIN_MS && (
                  <span className="day-chart__night-label">
                    <Icon name="moon" size={12} /> Noche
                  </span>
                )}
              </span>
            ))}
          {ticks.map((tick) => (
            <span key={tick} className="day-chart__grid" style={{ bottom: `${yPct(tick)}%` }} />
          ))}

          {points.map((point, index) => {
            const classes = [
              manual ? 'day-chart__dot' : 'day-chart__column',
              index === lastIndex && 'is-now',
              index === hovered && 'is-hovered',
            ]
              .filter(Boolean)
              .join(' ');
            const height = yPct(point.value);
            return (
              <span
                key={point.at}
                className={classes}
                style={
                  manual
                    ? { left: `${xPct(point.at)}%`, bottom: `${height}%` }
                    : { left: `${xPct(point.at)}%`, width: `${slotPct}%` }
                }
                onPointerEnter={() => setHovered(index)}
              >
                {!manual && (
                  <motion.i
                    style={{ height: `${height}%` }}
                    initial={reduceMotion ? false : { scaleY: 0 }}
                    animate={{ scaleY: 1 }}
                    transition={{ duration: 0.5, delay: index * 0.018, ease: [0.22, 1, 0.36, 1] }}
                  />
                )}
                {labeledAt.includes(point.at) && (
                  <b
                    className="day-chart__label tabular"
                    style={manual ? undefined : { bottom: `${height}%` }}
                  >
                    {format(point.value)}
                  </b>
                )}
              </span>
            );
          })}

          {active && (
            <span
              className="day-chart__tip"
              style={{
                left: `${Math.min(88, Math.max(12, xPct(active.at) + (manual ? 0 : slotPct / 2)))}%`,
                bottom: `${yPct(active.value)}%`,
              }}
            >
              <small>
                {manual
                  ? formatDay(active.at)
                  : `${timeFormat.format(active.at)} – ${timeFormat.format(active.at + HOUR_MS)}`}
              </small>
              <strong className="tabular">
                {format(active.value)} {unit}
              </strong>
            </span>
          )}
        </div>

        <div className="day-chart__axis-x">
          {axisTicks(from, to, manual).map((at) => (
            <span key={at} style={{ left: `${xPct(at)}%` }}>
              {manual ? formatDay(at) : hourFormat.format(at)}
            </span>
          ))}
        </div>
      </div>

      <figcaption className="visually-hidden">
        {stats
          ? `${nodeName}: entre ${format(stats.min)} ${unit} (${when(stats.minAt)}) y ` +
            `${format(stats.max)} ${unit} (${when(stats.maxAt)}), promedio ${format(stats.avg)} ${unit}.`
          : `${nodeName}: sin datos en el periodo.`}
      </figcaption>
    </figure>
  );
}
