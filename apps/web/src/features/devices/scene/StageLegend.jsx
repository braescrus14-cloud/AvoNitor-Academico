import { Link } from 'react-router';

import { Icon } from '@/components/ui/Icon';
import { formatDateTime, formatNumber } from '@/lib/format';

import { MOISTURE_SCALE_PCT } from './moisture';

/** La escala se dibuja en cinco bloques planos (la guía no usa degradados). */
const SCALE_STEPS = [0, 25, 50, 75, 100];

/**
 * Leyenda y estado del mapa: qué instante se ve (en vivo o reproducción), si llovía en esa
 * hora, qué partes del croquis son estimadas y la escala de la capa de humedad, con sus
 * extremos escritos para no depender solo del color.
 *
 * @param {{
 *   live: boolean,
 *   at: number,
 *   moistureOn: boolean,
 *   rainMm: number | null,
 *   irrigatingNames: string[],
 *   estimatedNote?: string | null,
 *   editTo?: string | null,
 * }} props `rainMm`: lluvia observada en la hora que se ve (`GET /weather/hours`);
 *   `estimatedNote`: lo que el croquis estima porque no está levantado; `editTo`: a dónde
 *   lleva «Editar el terreno» (solo para quien puede levantar la finca).
 */
export function StageLegend({
  live,
  at,
  moistureOn,
  rainMm,
  irrigatingNames,
  estimatedNote,
  editTo,
}) {
  return (
    <div className="stage-legend">
      <p className={live ? 'stage-badge is-live' : 'stage-badge'}>
        <span className="stage-badge__dot" aria-hidden="true" />
        {live ? 'En vivo' : `Reproduciendo · ${formatDateTime(new Date(at).toISOString())}`}
      </p>
      {rainMm > 0 && (
        <p className="stage-badge stage-badge--rain">
          <Icon name="rain" size={14} /> Lluvia: {formatNumber(rainMm, 1)} mm en la hora
        </p>
      )}
      {irrigatingNames.length > 0 && (
        <p className="stage-badge stage-badge--water">
          <Icon name="drop" size={14} /> Regando: {irrigatingNames.join(' y ')}
        </p>
      )}
      {estimatedNote && (
        <p className="stage-badge">
          <Icon name="info" size={14} /> {estimatedNote}
        </p>
      )}
      {editTo && (
        <Link to={editTo} className="stage-badge stage-badge--action">
          <Icon name="edit" size={14} /> Editar el terreno
        </Link>
      )}
      {moistureOn && (
        <div className="moisture-scale">
          <span>Humedad del suelo</span>
          <span className="moisture-scale__bar" aria-hidden="true">
            {SCALE_STEPS.map((step) => (
              <span key={step} style={{ '--wet': `${step}%` }} />
            ))}
          </span>
          <span className="moisture-scale__ends tabular">
            <span>Seco ≤ {MOISTURE_SCALE_PCT[0]} %</span>
            <span>Húmedo ≥ {MOISTURE_SCALE_PCT[1]} %</span>
          </span>
        </div>
      )}
    </div>
  );
}
