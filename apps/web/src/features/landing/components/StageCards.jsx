import { LiveIndicator } from '@/components/ui/LiveIndicator';
import { Metric } from '@/components/ui/Metric';
import { RecommendationStatus } from '@/components/ui/RecommendationStatus';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { seriesOf, trendOf } from '@/lib/live';
import { getVariable } from '@/lib/variables';

const SOIL = getVariable('soil_moisture_pct');

/**
 * Tarjetas que flotan sobre la portada, hechas con los mismos componentes de la app: la
 * humedad del suelo del nodo con su mini gráfica en vivo, y el estado de la válvula con lo
 * que recomienda el modelo.
 *
 * @param {{
 *   device?: object,
 *   readings: object[],
 *   recommendation?: { irrigation_recommended: boolean },
 *   updatedAt: number,
 *   isError: boolean,
 * }} props `device` es el nodo que se muestra (de `GET /devices`) y `readings` sus
 *   últimas lecturas (de `GET /telemetry/recent`).
 */
export function StageCards({ device, readings, recommendation, updatedAt, isError }) {
  if (!device) return null;
  const latest = readings.at(-1);

  return (
    <>
      <div className="stage-card stage-card--metric">
        <div className="stage-card__head">
          <span>
            <strong>{device.name}</strong>
            {device.lot && <small>{device.lot}</small>}
          </span>
          <LiveIndicator updatedAt={updatedAt} isError={isError} compact />
        </div>
        <Metric
          variable={SOIL}
          value={latest?.soil_moisture_pct ?? device.latest_reading?.soil_moisture_pct}
          series={seriesOf(readings, SOIL.key)}
          trend={trendOf(readings, SOIL.key)}
          pulseKey={latest?.ts}
        />
      </div>
      <div className="stage-card stage-card--valve">
        {device.valve_open ? (
          <StatusBadge tone="info" icon="drop" pulse>
            Regando
          </StatusBadge>
        ) : (
          <StatusBadge tone="off" icon="valve">
            Válvula cerrada
          </StatusBadge>
        )}
        {recommendation && (
          <RecommendationStatus recommended={recommendation.irrigation_recommended} />
        )}
      </div>
    </>
  );
}
