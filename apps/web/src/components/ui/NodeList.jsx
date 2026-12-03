import { formatNumber } from '@/lib/format';

import { Icon } from './Icon';

const stateOf = (snapshot) => {
  if (!snapshot.online) return { dot: '', text: 'Sin conexión' };
  if (snapshot.irrigating) return { dot: 'is-water', text: 'Regando' };
  return { dot: 'is-ok', text: 'En línea' };
};

/**
 * Lista de nodos del panel lateral (como la flota de una consola): estado escrito, lote y
 * humedad del suelo en el instante que se mira. Elegir uno lo selecciona y enfoca el mapa.
 *
 * @param {{
 *   snapshots: ReturnType<typeof import('@/lib/timeline').nodeSnapshots>,
 *   selectedNodeId: string | null,
 *   onSelect: (nodeId: string) => void,
 *   alertCounts?: Record<string, number>,
 * }} props
 */
export function NodeList({ snapshots, selectedNodeId, onSelect, alertCounts = {} }) {
  return (
    <ul className="pick-list">
      {snapshots.map((snapshot) => {
        const state = stateOf(snapshot);
        const alerts = alertCounts[snapshot.node_id] ?? 0;
        return (
          <li key={snapshot.node_id}>
            <button
              type="button"
              className={
                snapshot.node_id === selectedNodeId
                  ? 'pick-list__item is-selected'
                  : 'pick-list__item'
              }
              aria-pressed={snapshot.node_id === selectedNodeId}
              onClick={() => onSelect(snapshot.node_id)}
            >
              <span className={`status-dot ${state.dot}`} aria-hidden="true" />
              <span className="pick-list__text">
                <strong>{snapshot.name}</strong>
                <span>
                  {state.text}
                  {snapshot.lot && ` · ${snapshot.lot}`}
                  {alerts > 0 && (
                    <>
                      {' · '}
                      <Icon name="alert" size={12} /> {alerts} {alerts === 1 ? 'alerta' : 'alertas'}
                    </>
                  )}
                </span>
              </span>
              <span className="pick-list__value tabular">
                {typeof snapshot.soil === 'number' ? `${formatNumber(snapshot.soil, 1)} %` : '—'}
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}
