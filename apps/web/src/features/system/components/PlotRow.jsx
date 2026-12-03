import { useState } from 'react';
import { Link } from 'react-router';

import { connectNodeLink } from '@/app/routes';

import { Button } from '@/components/ui/Button';
import { Icon } from '@/components/ui/Icon';
import { formatNumber } from '@/lib/format';

// El identificador va aparte solo si el nombre no lo repite («nodo-01 (nodo-01)»).
const nodeLabel = (node) =>
  node.name === node.node_id ? node.node_id : `${node.name} (${node.node_id})`;

/**
 * Un lote de la tarjeta de la finca: su variedad y área, sus nodos (con el lápiz para editar
 * cada uno y el acceso a «Conectar nodo») y las acciones del lote. Borrar pide confirmar en la misma fila; si el lote tiene
 * nodos o lecturas, la API lo rechaza y el aviso dice por qué. Sin `canEditPlot` (el técnico
 * de mantenimiento) no hay acciones del lote, solo las de sus nodos.
 *
 * @param {{
 *   farmId: string,
 *   plot: { name: string, area_ha: number | null, variety: string | null },
 *   nodes: { node_id: string, name: string, online: boolean }[],
 *   editing: string | null,
 *   canEditPlot: boolean,
 *   onEditPlot: () => void,
 *   onEditNode: (nodeId: string) => void,
 *   onDelete: () => void,
 *   deleting: boolean,
 * }} props `nodes` son los de este lote; `editing` es lo que está abierto en la tarjeta.
 */
export function PlotRow({
  farmId,
  plot,
  nodes,
  editing,
  canEditPlot,
  onEditPlot,
  onEditNode,
  onDelete,
  deleting,
}) {
  const [confirming, setConfirming] = useState(false);
  const details = [plot.variety, plot.area_ha && `${formatNumber(plot.area_ha, 1)} ha`].filter(
    Boolean,
  );

  return (
    <li className="plot-row">
      <div className="plot-row__head">
        <span>
          <strong>{plot.name}</strong>
          {details.length > 0 && <span className="muted"> · {details.join(' · ')}</span>}
        </span>
        {canEditPlot && !confirming && (
          <span className="plot-row__actions">
            <button
              type="button"
              className="node-chip__edit"
              aria-label={`Editar ${plot.name}`}
              aria-pressed={editing === `plot:${plot.name}`}
              onClick={onEditPlot}
            >
              <Icon name="edit" size={16} /> Editar
            </button>
            <button
              type="button"
              className="node-chip__edit"
              aria-label={`Borrar ${plot.name}`}
              onClick={() => setConfirming(true)}
            >
              <Icon name="trash" size={16} /> Borrar
            </button>
          </span>
        )}
      </div>
      {confirming && (
        <div className="plot-row__confirm" role="group" aria-label={`Borrar ${plot.name}`}>
          <span>¿Borrar {plot.name} y sus cultivos?</span>
          <Button variant="ghost" size="sm" onClick={() => setConfirming(false)}>
            Cancelar
          </Button>
          <Button
            variant="danger"
            size="sm"
            icon="trash"
            disabled={deleting}
            onClick={() => {
              setConfirming(false);
              onDelete();
            }}
          >
            Borrar
          </Button>
        </div>
      )}
      {nodes.length === 0 ? (
        <span className="muted">Sin nodos</span>
      ) : (
        <ul className="node-chips">
          {nodes.map((node) => (
            <li key={node.node_id} className={node.online ? 'node-chip is-online' : 'node-chip'}>
              <span className="node-chip__dot" aria-hidden="true" />
              {nodeLabel(node)}
              <span className="visually-hidden">
                {node.online ? ', en línea' : ', desconectado'}
              </span>
              <button
                type="button"
                className="node-chip__edit"
                aria-label={`Editar ${nodeLabel(node)}`}
                aria-pressed={editing === node.node_id}
                onClick={() => onEditNode(node.node_id)}
              >
                <Icon name="edit" size={16} /> Editar
              </button>
              <Link
                {...connectNodeLink(farmId, node.node_id)}
                className="node-chip__edit"
                aria-label={`Conectar ${nodeLabel(node)}`}
              >
                <Icon name="wifi" size={16} /> Conectar
              </Link>
            </li>
          ))}
        </ul>
      )}
    </li>
  );
}
