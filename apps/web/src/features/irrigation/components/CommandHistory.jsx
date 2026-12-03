import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { Icon } from '@/components/ui/Icon';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { formatDateTime, formatDuration, formatNumber } from '@/lib/format';
import { commandDisplay, ORIGIN_LABELS } from '@/lib/irrigation';

/** Riegos que se ven al abrir; el resto con «Ver todos». */
const VISIBLE_ENTRIES = 6;

function When({ at }) {
  return (
    <td data-label="Cuándo">
      <TimeAgo value={at} />
      <span className="muted command-log__date">{formatDateTime(at)}</span>
    </td>
  );
}

function Liters({ value }) {
  return (
    <td data-label="Litros" className="command-log__num tabular">
      {typeof value === 'number' ? formatNumber(value, 1) : '—'}
    </td>
  );
}

function CommandRow({ command }) {
  const status = commandDisplay(command);
  return (
    <tr>
      <When at={command.issued_at} />
      <td data-label="Riego">
        <Icon name={command.action === 'start' ? 'drop' : 'valve'} size={14} />{' '}
        {command.action === 'start'
          ? `Riego de ${formatDuration(command.duration_s)}`
          : 'Apagado manual'}
      </td>
      <td data-label="Origen">
        {ORIGIN_LABELS[command.origin]}
        {command.requested_by && (
          <span className="muted command-log__date">{command.requested_by}</span>
        )}
      </td>
      <td data-label="Estado">
        <StatusBadge tone={status.tone} icon={status.icon}>
          {status.label}
        </StatusBadge>
        {command.detail && <span className="muted command-log__date">{command.detail}</span>}
      </td>
      <Liters value={command.water_volume_l} />
    </tr>
  );
}

function HandRow({ watering, canDelete, isDeleting, onDelete }) {
  return (
    <tr>
      <When at={watering.watered_at} />
      <td data-label="Riego">
        <Icon name="sprout" size={14} />{' '}
        {watering.duration_min
          ? `Riego a mano de ${formatDuration(watering.duration_min * 60)}`
          : 'Riego a mano'}
        {watering.notes && <span className="muted command-log__date">{watering.notes}</span>}
      </td>
      <td data-label="Origen">
        A mano, sin válvula
        {watering.created_by && (
          <span className="muted command-log__date">{watering.created_by}</span>
        )}
      </td>
      <td data-label="Estado">
        <StatusBadge tone="info" icon="edit">
          Anotado
        </StatusBadge>
        {canDelete && (
          <Button
            variant="ghost"
            size="sm"
            icon="trash"
            disabled={isDeleting}
            onClick={() => onDelete(watering.id)}
          >
            Borrar
          </Button>
        )}
      </td>
      <Liters value={watering.water_l} />
    </tr>
  );
}

/**
 * Registro de riegos de un nodo como tabla, el más reciente arriba: las órdenes a la válvula
 * y los riegos a mano que anotó alguien (marcados «A mano, sin válvula»). Dice cuándo, qué,
 * quién o qué lo dio, cómo terminó y cuántos litros. En celular cada fila es un bloque con
 * sus rótulos. Un riego a mano lo puede borrar quien lo anotó o el administrador.
 *
 * @param {{
 *   entries: ReturnType<typeof import('../handWatering').irrigationLog>,
 *   isAdmin: boolean,
 *   isDeleting: boolean,
 *   onDeleteHandWatering: (id: number) => void,
 * }} props
 */
export function CommandHistory({ entries, isAdmin, isDeleting, onDeleteHandWatering }) {
  const [expanded, setExpanded] = useState(false);
  const visible = expanded ? entries : entries.slice(0, VISIBLE_ENTRIES);
  return (
    <>
      <table className="command-log">
        <thead>
          <tr>
            <th scope="col">Cuándo</th>
            <th scope="col">Riego</th>
            <th scope="col">Origen</th>
            <th scope="col">Estado</th>
            <th scope="col" className="command-log__num">
              Litros
            </th>
          </tr>
        </thead>
        <tbody>
          {visible.map(({ kind, item }) =>
            kind === 'hand' ? (
              <HandRow
                key={`hand-${item.id}`}
                watering={item}
                canDelete={isAdmin || item.is_mine}
                isDeleting={isDeleting}
                onDelete={onDeleteHandWatering}
              />
            ) : (
              <CommandRow key={item.command_id} command={item} />
            ),
          )}
        </tbody>
      </table>
      {entries.length > VISIBLE_ENTRIES && (
        <Button variant="secondary" size="sm" onClick={() => setExpanded((value) => !value)}>
          {expanded ? 'Ver menos' : `Ver todos (${entries.length})`}
        </Button>
      )}
    </>
  );
}
