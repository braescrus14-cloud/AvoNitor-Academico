/**
 * Puntos de una línea de Recharts: las lecturas sueltas (que una línea no dibuja), todos si la
 * serie es escasa (`all`) y, si se pide, la última con un halo que late. El resto no lleva
 * punto; Recharts pide un elemento por cada uno, así que va un grupo vacío.
 *
 * @param {{ isolated: Set<number>, color: string, lastIndex?: number, all?: boolean }} options
 * @returns {(props: { cx?: number, cy?: number, index: number }) => import('react').ReactElement}
 */
export function chartDots({ isolated, color, lastIndex, all = false }) {
  return function ChartDot({ cx, cy, index, value }) {
    if (cx === undefined || cy === undefined || value === null || value === undefined) {
      return <g key={index} />;
    }
    if (index === lastIndex) {
      return (
        <g key={index} className="live-dot">
          <circle className="live-dot__halo" cx={cx} cy={cy} r={6} fill={color} />
          <circle cx={cx} cy={cy} r={4} fill={color} />
        </g>
      );
    }
    return all || isolated.has(index) ? (
      <circle key={index} cx={cx} cy={cy} r={3} fill={color} />
    ) : (
      <g key={index} />
    );
  };
}
