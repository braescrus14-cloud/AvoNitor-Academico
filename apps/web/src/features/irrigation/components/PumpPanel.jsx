import { toast } from 'sonner';

import { Card } from '@/components/ui/Card';
import { KeyValueList } from '@/components/ui/KeyValueList';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { errorReason } from '@/lib/api/client';
import { formatNumber } from '@/lib/format';
import { SOURCE_LABELS } from '@/lib/water';

import { useRecordWaterLevel } from '../api';
import { LevelForm } from './LevelForm';
import { SourceTank } from './SourceTank';

const liters = (value) => (value == null ? 'Sin dato' : `${formatNumber(value, 1)} L`);

/**
 * La bomba del nodo elegido: el agua que queda en su fuente (pozo o tanque) dibujada como un
 * tanque, el contador de litros de hoy y desde el alta y la medición a mano del nivel. En la red
 * no hay nivel que medir. Los litros por día van aparte, en la fila del agua de la página.
 *
 * @param {{ pump: object, nodeNames: string[], footer?: import('react').ReactNode }} props
 *   `pump` es un elemento de `GET /water/pumps`; `nodeNames`, los nombres de los nodos que
 *   riega; `footer`, lo que va al pie de la tarjeta (los botones de la administración).
 */
export function PumpPanel({ pump, nodeNames, footer }) {
  const record = useRecordWaterLevel(pump.id);
  const { level } = pump;
  const isNetwork = pump.source_kind === 'network';

  function submitLevel(data) {
    record.mutate(data, {
      onSuccess: () => toast.success('Nivel registrado'),
      onError: (error) =>
        toast.error('No se pudo registrar el nivel', { description: errorReason(error) }),
    });
  }

  return (
    <Card
      eyebrow={`Bomba · ${SOURCE_LABELS[pump.source_kind]}`}
      title={pump.name}
      action={
        pump.max_flow_lpm && (
          <StatusBadge tone="info" icon="waves">
            {formatNumber(pump.max_flow_lpm, 0)} L/min
          </StatusBadge>
        )
      }
    >
      <p className="muted pump-panel__nodes">Riega: {nodeNames.join(', ') || 'ningún nodo'}</p>

      <div className="pump-panel__counters">
        <p>
          <span className="muted">Hoy</span>
          <strong className="tabular">{liters(pump.water_today_l)}</strong>
        </p>
        <p>
          <span className="muted">Desde el alta</span>
          <strong className="tabular">{liters(pump.water_total_l)}</strong>
        </p>
      </div>

      {!isNetwork && (
        <div className="pump-panel__source">
          <SourceTank
            pct={level?.available_pct ?? null}
            label={
              level
                ? `Quedan unos ${formatNumber(level.available_l, 0)} litros en la fuente`
                : 'La fuente aún no tiene una medición'
            }
          />
          <div className="stack">
            {level ? (
              <KeyValueList
                items={[
                  { label: 'Disponible (estimado)', value: liters(level.available_l) },
                  { label: 'Capacidad', value: liters(pump.source_capacity_l) },
                  { label: 'Medido', value: <TimeAgo value={level.measured_at} /> },
                  { label: 'Regado desde la medición', value: liters(level.used_since_l) },
                ]}
              />
            ) : (
              <p className="muted">
                Registre cuánta agua hay en la fuente para estimar cuánta queda.
              </p>
            )}
          </div>
          <LevelForm
            capacityL={pump.source_capacity_l}
            isPending={record.isPending}
            onSubmit={submitLevel}
          />
        </div>
      )}
      {level && (
        <p className="muted pump-panel__hint">
          El disponible resta lo regado desde la medición; no cuenta la recarga del pozo. Mida de
          nuevo de vez en cuando.
        </p>
      )}

      {footer}
    </Card>
  );
}
