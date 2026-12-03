import { formatDuration, formatSignedNumber } from '@/lib/format';

import { Icon } from './Icon';

const DIRECTION_ICON = { up: 'trendUp', down: 'trendDown', flat: 'minus' };

/**
 * Si una variable sube, baja o se mantiene, con flecha, signo y el periodo comparado
 * ("+0,3 % en 1 min"). Compara dos lecturas y nada más: no dice si el cambio es bueno o malo.
 *
 * @param {{
 *   trend: { delta: number, spanMs: number } | null,
 *   decimals: number,
 *   unit: string,
 * }} props `trend` sale de `trendOf` (lib/live.js).
 */
export function TrendDelta({ trend, decimals, unit }) {
  if (!trend || trend.spanMs <= 0) return null;
  // Un cambio menor que la resolución con que se muestra la variable se lee como estable.
  const resolution = 10 ** -decimals;
  const direction =
    Math.abs(trend.delta) < resolution / 2 ? 'flat' : trend.delta > 0 ? 'up' : 'down';

  return (
    <span className={`trend trend--${direction}`}>
      <Icon name={DIRECTION_ICON[direction]} size={14} strokeWidth={2.4} />
      <span className="tabular">
        {direction === 'flat' ? 'Estable' : `${formatSignedNumber(trend.delta, decimals)} ${unit}`}
      </span>
      <span className="trend__span">en {formatDuration(Math.round(trend.spanMs / 1000))}</span>
    </span>
  );
}
