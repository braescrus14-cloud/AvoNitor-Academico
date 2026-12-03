import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { KeyValueList } from '@/components/ui/KeyValueList';
import { RecommendationStatus } from '@/components/ui/RecommendationStatus';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { formatNumber } from '@/lib/format';
import { SENSOR_VARIABLES, formatVariableValue } from '@/lib/variables';

import { ModelCard } from './ModelCard';

/**
 * Los datos de una etapa del recorrido: lo último de cada nodo (sensores), el clima que entra
 * al modelo, la ficha del modelo (o que aún está pendiente) y la última recomendación de cada
 * nodo (resultado).
 *
 * @param {{
 *   stage: 'sensors' | 'weather' | 'model' | 'result',
 *   devices: object[],
 *   weather: object | undefined,
 *   model: object | null | undefined,
 *   latest: object[],
 *   nodeNames: Record<string, string>,
 * }} props
 */
export function StagePanel({ stage, devices, weather, model, latest, nodeNames }) {
  if (stage === 'sensors') {
    if (devices.length === 0) return <EmptyState icon="chip" message="La finca no tiene nodos." />;
    return (
      <div className="stage-grid">
        {devices.map((device) => (
          <section key={device.node_id} className="stage-node">
            <header className="row">
              <strong>{device.name}</strong>
              <StatusBadge
                tone={device.online ? 'ok' : 'off'}
                icon={device.online ? 'wifi' : 'wifiOff'}
              >
                {device.online ? 'En línea' : 'Sin conexión'}
              </StatusBadge>
            </header>
            <KeyValueList
              items={[
                ...SENSOR_VARIABLES.map((variable) => ({
                  label: variable.shortLabel,
                  value:
                    formatVariableValue(variable, device.latest_reading?.[variable.key]) ?? '—',
                })),
                {
                  label: 'Última lectura',
                  value: device.latest_reading?.ts ? (
                    <TimeAgo value={device.latest_reading.ts} />
                  ) : (
                    'Sin lecturas'
                  ),
                },
              ]}
            />
          </section>
        ))}
      </div>
    );
  }

  if (stage === 'weather') {
    if (!weather)
      return <EmptyState icon="cloud" message="Aún no hay clima consultado para la finca." />;
    return (
      <div className="stage-grid">
        <KeyValueList
          items={[
            {
              label: 'Lluvia de las últimas 24 h',
              value: `${formatNumber(weather.precipitation_mm, 1) ?? '—'} mm`,
            },
            {
              label: 'Prob. de lluvia en 12 h',
              value: `${formatNumber(weather.precipitation_probability_pct) ?? '—'} %`,
            },
            { label: 'Fuente', value: weather.source },
            { label: 'Consultado', value: <TimeAgo value={weather.fetched_at} /> },
          ]}
        />
        <p className="muted stage-note">
          Con una probabilidad de lluvia de 70 % o más en las próximas 24 h el sistema no recomienda
          regar, diga lo que diga el modelo.
        </p>
      </div>
    );
  }

  if (stage === 'model') {
    if (model) return <ModelCard model={model} />;
    return (
      <Card eyebrow="Modelo en uso" title="Pendiente de integrar">
        <EmptyState
          icon="brain"
          message="El modelo de riego se integra cuando termine su entrenamiento. Mientras tanto el sistema no recomienda regar; el riego lo enciende usted desde Riego."
        />
      </Card>
    );
  }

  if (latest.length === 0) {
    return <EmptyState icon="drop" message="El modelo aún no ha dado ninguna recomendación." />;
  }
  return (
    <div className="stage-grid">
      {latest.map((run) => (
        <section key={run.node_id} className="stage-node">
          <header className="row">
            <strong>{nodeNames[run.node_id] ?? run.node_id}</strong>
            <span className="muted">
              <TimeAgo value={run.created_at} />
            </span>
          </header>
          <RecommendationStatus recommended={run.irrigation_recommended} />
          {typeof run.probability === 'number' && (
            <p className="muted">
              Probabilidad de necesitar riego: {formatNumber(run.probability * 100)} %
            </p>
          )}
          {run.reason && <p className="stage-note">{run.reason}</p>}
        </section>
      ))}
    </div>
  );
}
