import { useState } from 'react';

import { QueryState } from '@/components/ui/QueryState';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { formatNumber } from '@/lib/format';
import { barHeights, HISTORY_RANGES } from '@/lib/water';

import { usePumpHistory } from '../api';

const dayFormat = new Intl.DateTimeFormat('es-CO', { weekday: 'short', day: 'numeric' });
const longFormat = new Intl.DateTimeFormat('es-CO', { day: 'numeric', month: 'long' });
// Un día de la API (`2026-11-22`) a medianoche local, para que el formato no cambie de día.
const dateOf = (day) => new Date(`${day}T12:00:00`);

/**
 * Litros por día de una bomba como barras, con el total del periodo y un selector de 7 o 30
 * días. Cada barra lleva su valor para el lector de pantalla.
 *
 * @param {{ pumpId: string }} props
 */
export function WaterHistory({ pumpId }) {
  const [range, setRange] = useState(HISTORY_RANGES[0].value);
  const history = usePumpHistory(pumpId, Number(range));
  return (
    <section className="water-history" aria-labelledby="water-history-title">
      <div className="water-history__head">
        <h3 id="water-history-title" className="water-history__title">
          Litros por día
        </h3>
        <SegmentedControl
          label="Periodo"
          options={HISTORY_RANGES}
          value={range}
          onChange={setRange}
        />
      </div>
      <QueryState query={history} skeleton={{ height: 140 }}>
        {(data) => {
          const heights = barHeights(data.days);
          const dense = data.days.length > 14;
          return (
            <>
              <p className="water-history__total">
                <strong className="tabular">{formatNumber(data.total_l, 1)} L</strong> en{' '}
                {data.days.length} días
              </p>
              <ol className={`water-bars${dense ? ' water-bars--dense' : ''}`}>
                {data.days.map((day, index) => (
                  <li
                    key={day.day}
                    className="water-bars__day"
                    title={`${longFormat.format(dateOf(day.day))}: ${formatNumber(day.water_l, 1)} L`}
                  >
                    <span className="visually-hidden">
                      {longFormat.format(dateOf(day.day))}: {formatNumber(day.water_l, 1)} litros
                    </span>
                    <span
                      className="water-bars__bar"
                      style={{ '--bar': heights[index] }}
                      aria-hidden="true"
                    />
                    {(!dense || index % 5 === 0 || index === data.days.length - 1) && (
                      <span className="water-bars__label" aria-hidden="true">
                        {dayFormat.format(dateOf(day.day))}
                      </span>
                    )}
                  </li>
                ))}
              </ol>
            </>
          );
        }}
      </QueryState>
    </section>
  );
}
