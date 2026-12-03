import {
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

import { SPARSE_POINTS, intervalMs, splitNodeRuns, timeAxis } from '../chartGaps';
import { chartDots } from './chartDots';
import { COMPARE_TONES, mergeSeries } from '../compare';

const CHART_HEIGHT_PX = 260;

/**
 * El tramo de un solo punto lleva punto, porque una línea no lo dibuja. Entre las filas de un
 * tramo puede haber filas de otros nodos, así que aquí no sirve mirar los vecinos.
 */
const loneRun = (rows, key) => {
  const indexes = rows.flatMap((row, index) => (row[key] === undefined ? [] : [index]));
  return new Set(indexes.length === 1 ? indexes : []);
};

/**
 * Una variable de varios nodos en la misma gráfica: una línea por nodo con su color, el mismo
 * de la tabla de arriba, que hace de leyenda. La línea de un nodo se corta donde no tiene
 * datos. El pH, que se registra a mano, va en puntos sueltos.
 *
 * @param {{
 *   series: { nodeId: string, interval?: string, points: { ts: string, avg: number }[] }[],
 *   variable: { label: string, unit: string, decimals: number, range: [number, number], manual?: boolean, states?: object },
 *   nodeNames: Record<string, string>,
 * }} props
 */
export function CompareChart({ series, variable, nodeNames }) {
  const merged = mergeSeries(series, variable);
  const nodeIds = series.map((item) => item.nodeId);
  const { rows, lines } = splitNodeRuns(merged, nodeIds, intervalMs(series[0]?.interval));
  const data = variable.manual ? merged : rows;
  const yDomain = variable.states ? { domain: variable.range } : {};
  const axis = timeAxis(merged[0]?.time ?? 0, merged.at(-1)?.time ?? 0);
  const colorOf = (nodeId) => COMPARE_TONES[nodeIds.indexOf(nodeId) % COMPARE_TONES.length];
  const nameOf = (nodeId) => nodeNames[nodeId] ?? nodeId;
  const pointCount = Object.fromEntries(series.map((item) => [item.nodeId, item.points.length]));

  return (
    <figure className="history-chart">
      <figcaption className="visually-hidden">
        {variable.label} ({variable.unit}) de{' '}
        {series.map((item) => nodeNames[item.nodeId] ?? item.nodeId).join(', ')}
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
            formatter={(value, name) => [
              `${formatNumber(value, variable.decimals)} ${variable.unit}`,
              name,
            ]}
            contentStyle={{
              background: 'var(--surface-raised)',
              border: '1px solid var(--border)',
              borderRadius: 12,
              boxShadow: 'var(--shadow-md)',
            }}
          />
          {variable.manual
            ? nodeIds.map((nodeId) => (
                <Scatter
                  isAnimationActive={false}
                  key={nodeId}
                  name={nameOf(nodeId)}
                  dataKey={nodeId}
                  fill={colorOf(nodeId)}
                />
              ))
            : lines.map(({ nodeId, key }) => (
                // Cada tramo une solo sus filas: las de otros nodos quedan en blanco para él.
                <Line
                  key={key}
                  name={nameOf(nodeId)}
                  dataKey={key}
                  stroke={colorOf(nodeId)}
                  strokeWidth={2.5}
                  dot={chartDots({
                    isolated: loneRun(data, key),
                    color: colorOf(nodeId),
                    all: pointCount[nodeId] <= SPARSE_POINTS,
                  })}
                  connectNulls
                  activeDot={{ r: 4, strokeWidth: 0, fill: colorOf(nodeId) }}
                  isAnimationActive={false}
                />
              ))}
        </ComposedChart>
      </ResponsiveContainer>
    </figure>
  );
}
