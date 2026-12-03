import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Scatter,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

import { formatDateTime, formatNumber } from '@/lib/format';
import { toDisplayNumber } from '@/lib/variables';

import { SPARSE_POINTS, breakGaps, intervalMs, isolatedIndexes, timeAxis } from '../chartGaps';
import { chartDots } from './chartDots';
import { gapAreas } from './gapAreas';

const CHART_HEIGHT_PX = 280;
/** Opacidad de la banda mín–máx: se ve como contexto sin competir con el promedio. */
const BAND_OPACITY = 0.16;

/**
 * Gráfica de una variable: línea del promedio con el color de la variable y banda
 * mínimo–máximo suave del mismo color. Las variables manuales (pH) se pintan como puntos
 * sueltos porque entre dos mediciones no hay datos. La luz llega como fracción 0–1 de lecturas
 * con luz y se dibuja en % del tiempo, siempre de 0 a 100. Un hueco sin datos corta la línea y
 * se sombrea; en rangos largos el eje marca cada día una vez.
 *
 * @param {{
 *   points: { ts: string, avg: number, min: number, max: number }[],
 *   variable: { label: string, unit: string, decimals: number, tone: string, range: [number, number], manual?: boolean, states?: object },
 *   interval?: string,
 * }} props `interval`: el de `GET /telemetry/history` (`1h`, `1d`), para saber qué es un hueco.
 */
export function HistoryChart({ points, variable, interval }) {
  const measured = points.map((point) => ({
    time: new Date(point.ts).getTime(),
    avg: toDisplayNumber(variable, point.avg),
    min: toDisplayNumber(variable, point.min),
    max: toDisplayNumber(variable, point.max),
  }));
  // La luz va siempre de 0 a 100 %: con la escala automática, pocas horas de diferencia
  // parecerían un cambio grande.
  const yDomain = variable.states ? { domain: variable.range } : {};
  // El pH son mediciones sueltas: entre dos no hay hueco que cortar.
  const { rows: data, gaps } = variable.manual
    ? { rows: measured, gaps: [] }
    : breakGaps(measured, { avg: null, min: null, max: null }, intervalMs(interval));
  const spanMs = measured.length > 1 ? measured.at(-1).time - measured[0].time : 0;
  const axis = timeAxis(measured[0]?.time ?? 0, measured.at(-1)?.time ?? 0);
  const color = `var(--var-${variable.tone})`;
  const formatValue = (value) =>
    Array.isArray(value)
      ? `${formatNumber(value[0], variable.decimals)} – ${formatNumber(value[1], variable.decimals)} ${variable.unit}`
      : `${formatNumber(value, variable.decimals)} ${variable.unit}`;

  return (
    <figure className="history-chart">
      <figcaption className="visually-hidden">
        {variable.label} ({variable.unit}) entre {formatDateTime(points[0].ts)} y{' '}
        {formatDateTime(points.at(-1).ts)}
      </figcaption>
      <ResponsiveContainer width="100%" height={CHART_HEIGHT_PX}>
        <ComposedChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
          <CartesianGrid stroke="var(--chart-grid)" strokeDasharray="4 6" vertical={false} />
          <XAxis
            dataKey="time"
            type="number"
            scale="time"
            domain={['dataMin', 'dataMax']}
            ticks={axis.ticks}
            tickFormatter={axis.format}
            minTickGap={32}
            stroke="var(--text-subtle)"
            tickLine={false}
            axisLine={false}
            fontSize={12}
          />
          <YAxis
            {...yDomain}
            stroke="var(--text-subtle)"
            tickLine={false}
            axisLine={false}
            fontSize={12}
            width={56}
          />
          <Tooltip
            labelFormatter={formatDateTime}
            formatter={(value, name) => [formatValue(value), name]}
            cursor={{ stroke: color, strokeDasharray: '4 4' }}
            contentStyle={{
              background: 'var(--surface-raised)',
              border: '1px solid var(--border)',
              borderRadius: 12,
              boxShadow: 'var(--shadow-md)',
            }}
          />
          {gapAreas({ gaps, spanMs })}
          {variable.manual ? (
            <Scatter isAnimationActive={false} name={variable.label} dataKey="avg" fill={color} />
          ) : (
            <>
              <Area
                name="Mín – máx"
                dataKey={(point) => (point.min === null ? null : [point.min, point.max])}
                stroke="none"
                fill={color}
                fillOpacity={BAND_OPACITY}
                isAnimationActive={false}
              />
              <Line
                name="Promedio"
                dataKey="avg"
                stroke={color}
                strokeWidth={2.5}
                dot={chartDots({
                  isolated: isolatedIndexes(data, 'avg'),
                  color,
                  all: measured.length <= SPARSE_POINTS,
                })}
                activeDot={{ r: 5, strokeWidth: 0, fill: color }}
                isAnimationActive={false}
              />
            </>
          )}
        </ComposedChart>
      </ResponsiveContainer>
    </figure>
  );
}
