import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { TrendDelta } from '@/components/ui/TrendDelta';
import { formatDateTime, formatNumber, formatTime } from '@/lib/format';
import { trendOf } from '@/lib/live';
import { formatState, formatVariableValue, toDisplayNumber } from '@/lib/variables';

import { breakGaps, isolatedIndexes } from '../chartGaps';
import { chartDots } from './chartDots';
import { gapAreas } from './gapAreas';

const CHART_HEIGHT_PX = 280;
/** Con lecturas cada pocos segundos, el eje muestra también los segundos. */
const secondsFormat = new Intl.DateTimeFormat('es-CO', {
  hour: 'numeric',
  minute: '2-digit',
  second: '2-digit',
});
/**
 * La tendencia del encabezado compara contra cinco minutos atrás. Si en ese momento no hubo
 * lectura (el nodo estuvo apagado), compara contra la anterior y dice el tiempo real.
 */
const TREND_WINDOW_MS = 5 * 60_000;

/**
 * Gráfica en vivo de una variable: las lecturas crudas más recientes del nodo, sin agrupar,
 * que avanzan solas al llegar cada una. Encima, la última lectura, su tendencia y cuántas
 * lecturas hay en la ventana. La luz (sí/no) se dibuja en escalones entre «Oscuro» e
 * «Iluminado» y, en vez del cambio, dice qué parte de la ventana tuvo luz. Si el nodo dejó de
 * enviar un rato, la línea se corta y el hueco dice «Sin lecturas»; la última lectura late.
 *
 * @param {{
 *   readings: { seq: number, ts: string }[],
 *   variable: { key: string, label: string, unit: string, decimals: number, tone: string, range: [number, number], states?: { on: string, off: string } },
 * }} props `readings` de `GET /telemetry/recent`, en orden cronológico.
 */
export function LiveHistoryChart({ readings, variable }) {
  const measured = readings
    .map((reading) => ({
      time: Date.parse(reading.ts),
      value: toDisplayNumber(variable, reading[variable.key]),
    }))
    .filter((point) => point.value !== null);
  const { rows: data, gaps } = breakGaps(measured, { value: null });
  const spanMs = measured.length > 1 ? measured.at(-1).time - measured[0].time : 0;
  const last = readings.at(-1);
  const lastValue = last?.[variable.key];
  const lastState = formatState(variable, lastValue);
  const color = `var(--var-${variable.tone})`;
  const isBinary = Boolean(variable.states);
  const [rangeMin, rangeMax] = variable.range;
  // En la luz el eje solo tiene dos valores, 0 (Oscuro) y 100 (Iluminado).
  const formatValue = (value) =>
    isBinary ? formatState(variable, value >= rangeMax) : formatNumber(value, variable.decimals);
  const tooltipValue = (value) =>
    isBinary ? formatValue(value) : `${formatValue(value)} ${variable.unit}`;
  const lightShare =
    isBinary && measured.length > 0
      ? measured.reduce((sum, point) => sum + point.value, 0) / measured.length / rangeMax
      : null;
  const binaryAxis = isBinary ? { domain: variable.range, ticks: [rangeMin, rangeMax] } : {};

  return (
    <div className="stack">
      <div className="live-summary" style={{ '--summary-color': color }}>
        <div>
          <span className="live-summary__label">Última lectura</span>
          <strong className="live-summary__value">
            {lastState ? (
              lastState
            ) : typeof lastValue === 'number' ? (
              <>
                <AnimatedNumber value={lastValue} format={formatValue} />
                <small>{variable.unit}</small>
              </>
            ) : (
              '—'
            )}
          </strong>
          {last && (
            <span className="muted">
              #{last.seq} · <TimeAgo value={last.ts} />
            </span>
          )}
        </div>
        <div>
          {isBinary ? (
            <>
              <span className="live-summary__label">En la ventana</span>
              <span className="tabular">{formatVariableValue(variable, lightShare) ?? '—'}</span>
            </>
          ) : (
            <>
              <span className="live-summary__label">Cambio reciente</span>
              <TrendDelta
                trend={trendOf(readings, variable.key, TREND_WINDOW_MS)}
                decimals={variable.decimals}
                unit={variable.unit}
              />
            </>
          )}
          <span className="muted tabular">{measured.length} lecturas en la ventana</span>
        </div>
      </div>
      <figure className="history-chart">
        <figcaption className="visually-hidden">
          {variable.label}
          {isBinary ? '' : ` (${variable.unit})`}: últimas {measured.length} lecturas
        </figcaption>
        <ResponsiveContainer width="100%" height={CHART_HEIGHT_PX}>
          <LineChart data={data} margin={{ top: 8, right: 12, bottom: 0, left: -12 }}>
            <CartesianGrid stroke="var(--chart-grid)" strokeDasharray="4 6" vertical={false} />
            <XAxis
              dataKey="time"
              type="number"
              scale="time"
              domain={['dataMin', 'dataMax']}
              tickFormatter={formatTime}
              minTickGap={40}
              stroke="var(--text-subtle)"
              tickLine={false}
              axisLine={false}
              fontSize={12}
            />
            <YAxis
              domain={['auto', 'auto']}
              {...binaryAxis}
              stroke="var(--text-subtle)"
              tickLine={false}
              axisLine={false}
              fontSize={12}
              width={isBinary ? 76 : 56}
              tickFormatter={formatValue}
            />
            <Tooltip
              labelFormatter={(time) => secondsFormat.format(time)}
              formatter={(value) => [tooltipValue(value), variable.label]}
              cursor={{ stroke: color, strokeDasharray: '4 4' }}
              contentStyle={{
                background: 'var(--surface-raised)',
                border: '1px solid var(--border)',
                borderRadius: 12,
                boxShadow: 'var(--shadow-md)',
              }}
            />
            {gapAreas({ gaps, spanMs })}
            {/* Sin animación de entrada: cada lectura nueva solo corre la línea. */}
            <Line
              type={isBinary ? 'stepAfter' : 'linear'}
              dataKey="value"
              name={variable.label}
              stroke={color}
              strokeWidth={2.5}
              dot={chartDots({
                isolated: isolatedIndexes(data, 'value'),
                color,
                lastIndex: data.length - 1,
              })}
              activeDot={{ r: 5, strokeWidth: 0, fill: color }}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </figure>
      {/* Sin punto final: la hora ya termina en «p. m.». */}
      {last && <p className="muted">Ventana hasta {formatDateTime(last.ts)}</p>}
    </div>
  );
}
