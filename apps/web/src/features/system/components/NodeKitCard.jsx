import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Icon } from '@/components/ui/Icon';
import { StatusBadge } from '@/components/ui/StatusBadge';

import { kitSummary } from '../kit';
import { KitEditor } from './KitEditor';

/**
 * Kit de un nodo: qué sensores lleva, con la clave con que se identifica cada uno, y el
 * botón para cambiarlo. Un nodo sin kit definido muestra el de fábrica del firmware.
 *
 * @param {{
 *   kit: {
 *     node_id: string, farm_id: string, name: string, defined: boolean,
 *     items: { model: string, count: number }[],
 *     sensors: { key: string, model: string, label: string, unit: string }[],
 *   },
 *   catalog: object[],
 *   farmName?: string,
 * }} props
 */
export function NodeKitCard({ kit, catalog, farmName }) {
  const [editing, setEditing] = useState(false);

  return (
    <Card
      className="node-kit-card"
      eyebrow={`${kit.node_id} · ${farmName ?? kit.farm_id}`}
      title={kit.name}
      action={
        kit.defined ? (
          <StatusBadge tone="ok" icon="check">
            Definido
          </StatusBadge>
        ) : (
          <StatusBadge tone="info" icon="chip">
            De fábrica
          </StatusBadge>
        )
      }
    >
      <p className="node-kit__summary tabular">{kitSummary(kit.items)}</p>
      {editing ? (
        <KitEditor kit={kit} catalog={catalog} onDone={() => setEditing(false)} />
      ) : (
        <>
          <ul className="node-kit__sensors">
            {kit.sensors.map((sensor) => (
              <li key={sensor.key}>
                <Icon name="chip" size={16} />
                <span>
                  <strong>{sensor.label}</strong>
                  <span className="muted">
                    {sensor.model} · {sensor.unit}
                  </span>
                </span>
                <code>{sensor.key}</code>
              </li>
            ))}
          </ul>
          <Button variant="secondary" size="sm" icon="layers" onClick={() => setEditing(true)}>
            {kit.defined ? 'Cambiar kit' : 'Definir kit'}
          </Button>
        </>
      )}
    </Card>
  );
}
