import { formatNumber } from '@/lib/format';
import { toScalePct } from '@/lib/scale';
import { formatState, toDisplayNumber } from '@/lib/variables';

import { AnimatedNumber } from './AnimatedNumber';
import { Icon } from './Icon';
import { ScaleBar } from './ScaleBar';
import { Sparkline } from './Sparkline';
import { TrendDelta } from './TrendDelta';

/**
 * Dato de un sensor: ícono con el color de la variable, nombre, valor animado y unidad. Con
 * `series` dibuja la mini gráfica de las últimas lecturas (vista en vivo); sin ella, una barra
 * con su posición en el rango del contrato. Sin valor muestra "Sin dato" en vez de un cero
 * que parezca una medición. Una variable de sí/no (la luz) muestra su estado en texto.
 *
 * @param {{
 *   variable: { label: string, shortLabel: string, unit: string, decimals: number, icon: string, range: [number, number], tone: string },
 *   value: number | boolean | null | undefined,
 *   muted?: boolean,
 *   compact?: boolean,
 *   series?: (number | null)[],
 *   trend?: { delta: number, spanMs: number } | null,
 *   pulseKey?: string,
 * }} props Una entrada de lib/variables.js y su valor crudo; `series`, `trend` y `pulseKey`
 *   salen de las lecturas recientes (lib/live.js).
 */
export function Metric({
  variable,
  value,
  muted = false,
  compact = false,
  series,
  trend,
  pulseKey,
}) {
  const state = formatState(variable, value);
  const hasValue = typeof value === 'number';
  const isLive = Array.isArray(series);
  const classes = [
    'metric',
    muted && 'metric--muted',
    compact && 'metric--compact',
    isLive && 'metric--live',
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <div className={classes} style={{ '--metric-color': `var(--var-${variable.tone})` }}>
      <span className="metric__icon">
        <Icon name={variable.icon} size={16} />
      </span>
      <span className="metric__label">{variable.shortLabel}</span>
      {state ? (
        <span className="metric__value">{state}</span>
      ) : hasValue ? (
        <span className="metric__value">
          <AnimatedNumber
            value={value}
            format={(latest) => formatNumber(latest, variable.decimals)}
          />
          <span className="metric__unit">{variable.unit}</span>
        </span>
      ) : (
        <span className="metric__empty">Sin dato</span>
      )}
      {!muted && hasValue && trend && (
        <span className="metric__trend">
          <TrendDelta trend={trend} decimals={variable.decimals} unit={variable.unit} />
        </span>
      )}
      {isLive ? (
        <span className="metric__chart">
          <Sparkline
            values={series}
            tone={variable.tone}
            muted={muted}
            pulseKey={pulseKey}
            height={compact ? 30 : 40}
            label={`${variable.label}: últimas lecturas`}
          />
        </span>
      ) : (
        !compact && (
          <ScaleBar
            pct={toScalePct(toDisplayNumber(variable, value), variable.range)}
            tone={variable.tone}
          />
        )
      )}
    </div>
  );
}
