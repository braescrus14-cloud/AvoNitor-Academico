import { useState } from 'react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { QueryState } from '@/components/ui/QueryState';
import { errorReason } from '@/lib/api/client';

import {
  useCreateNode,
  useCreatePlot,
  useDeletePlot,
  useFarmPlots,
  useUpdateFarm,
  useUpdateNode,
  useUpdatePlot,
} from '../api';
import { FarmForm } from './FarmForm';
import { NodeForm } from './NodeForm';
import { PlotForm } from './PlotForm';
import { PlotRow } from './PlotRow';

/**
 * Tarjeta de una finca: cuántos nodos tiene en línea, sus lotes con cada nodo y su estado, y
 * los formularios para editar la finca, agregar, editar o borrar un lote, y registrar o
 * editar un nodo (el lápiz junto a cada lote y cada nodo). Un nodo necesita un lote: sin
 * lotes, «Agregar nodo» queda desactivado. Sin `canManageFarms` (el técnico de mantenimiento)
 * solo quedan los nodos: la finca y los lotes no se editan.
 *
 * @param {{
 *   farm: { id: string, name: string, municipality: string, latitude: number, longitude: number },
 *   nodes: { node_id: string, name: string, lot: string, online: boolean,
 *     latitude: number | null, longitude: number | null }[],
 *   counts: { nodes: number, online: number },
 *   canManageFarms: boolean,
 * }} props `nodes` son los de esta finca (`GET /devices`).
 */
export function FarmSetupItem({ farm, nodes, counts, canManageFarms }) {
  const plots = useFarmPlots(farm.id);
  const createPlot = useCreatePlot();
  const createNode = useCreateNode();
  const updateFarm = useUpdateFarm();
  const updateNode = useUpdateNode();
  const updatePlot = useUpdatePlot();
  const deletePlot = useDeletePlot();
  // Qué formulario está abierto en la tarjeta: «edit», «plot», «node», «plot:<lote>» del lote
  // que se edita, el id del nodo que se edita o ninguno.
  const [adding, setAdding] = useState(null);
  const editedNode = nodes.find((node) => node.node_id === adding);
  const plotList = plots.data ?? [];
  const editedPlot = plotList.find((plot) => adding === `plot:${plot.name}`);

  function addPlot(plot) {
    createPlot.mutate(
      { farmId: farm.id, plot },
      {
        onSuccess: () => {
          setAdding(null);
          toast.success('Lote agregado', { description: `${plot.name} en ${farm.name}` });
        },
        onError: (error) => toast.error('No se pudo agregar', { description: errorReason(error) }),
      },
    );
  }

  function saveFarm(changes) {
    updateFarm.mutate(
      { farmId: farm.id, changes },
      {
        onSuccess: (saved) => {
          setAdding(null);
          toast.success('Finca actualizada', { description: saved.name });
        },
        onError: (error) =>
          toast.error('No se pudo actualizar', { description: errorReason(error) }),
      },
    );
  }

  function saveNode(changes) {
    updateNode.mutate(
      { farmId: farm.id, nodeId: editedNode.node_id, changes },
      {
        onSuccess: (saved) => {
          setAdding(null);
          toast.success('Nodo actualizado', { description: `${saved.name} · ${saved.lot}` });
        },
        onError: (error) =>
          toast.error('No se pudo actualizar', { description: errorReason(error) }),
      },
    );
  }

  function savePlot(changes) {
    updatePlot.mutate(
      { farmId: farm.id, plotName: editedPlot.name, changes },
      {
        onSuccess: (saved) => {
          setAdding(null);
          toast.success('Lote actualizado', { description: saved.name });
        },
        onError: (error) =>
          toast.error('No se pudo actualizar', { description: errorReason(error) }),
      },
    );
  }

  function removePlot(plotName) {
    deletePlot.mutate(
      { farmId: farm.id, plotName },
      {
        onSuccess: () => {
          if (adding === `plot:${plotName}`) setAdding(null);
          toast.success('Lote borrado', { description: `${plotName} de ${farm.name}` });
        },
        onError: (error) => toast.error('No se pudo borrar', { description: errorReason(error) }),
      },
    );
  }

  function addNode(node) {
    createNode.mutate(
      { ...node, farm_id: farm.id },
      {
        onSuccess: () => {
          setAdding(null);
          toast.success('Nodo registrado', {
            description: `${node.name} aparece en línea cuando se conecte con «${node.node_id}».`,
          });
        },
        onError: (error) =>
          toast.error('No se pudo registrar', { description: errorReason(error) }),
      },
    );
  }

  return (
    <li className="farm-setup">
      <header className="farm-setup__head">
        <div>
          <span className="farm-setup__eyebrow">
            {farm.id} · {farm.municipality}
          </span>
          <strong>{farm.name}</strong>
        </div>
        {counts.nodes === 0 ? (
          <StatusBadge tone="off">Sin nodos</StatusBadge>
        ) : (
          <StatusBadge tone={counts.online === counts.nodes ? 'ok' : 'warning'} icon="wifi">
            {counts.online} de {counts.nodes} en línea
          </StatusBadge>
        )}
      </header>
      <div className="row farm-setup__actions">
        {canManageFarms && (
          <>
            <Button variant="ghost" size="sm" icon="edit" onClick={() => setAdding('edit')}>
              Editar finca
            </Button>
            <Button variant="secondary" size="sm" icon="plus" onClick={() => setAdding('plot')}>
              Agregar lote
            </Button>
          </>
        )}
        <Button
          variant="secondary"
          size="sm"
          icon="chip"
          disabled={plotList.length === 0}
          onClick={() => setAdding('node')}
        >
          Agregar nodo
        </Button>
      </div>
      {adding === 'edit' && (
        <FarmForm
          farm={farm}
          onSave={saveFarm}
          onCancel={() => setAdding(null)}
          isPending={updateFarm.isPending}
        />
      )}
      {adding === 'plot' && (
        <PlotForm
          onCreate={addPlot}
          onCancel={() => setAdding(null)}
          isPending={createPlot.isPending}
        />
      )}
      {adding === 'node' && (
        <NodeForm
          plots={plotList}
          onCreate={addNode}
          onCancel={() => setAdding(null)}
          isPending={createNode.isPending}
        />
      )}
      {editedPlot && (
        <PlotForm
          key={editedPlot.name}
          plot={editedPlot}
          onSave={savePlot}
          onCancel={() => setAdding(null)}
          isPending={updatePlot.isPending}
        />
      )}
      {editedNode && (
        <NodeForm
          key={editedNode.node_id}
          plots={plotList}
          node={editedNode}
          onSave={saveNode}
          onCancel={() => setAdding(null)}
          isPending={updateNode.isPending}
        />
      )}
      <QueryState query={plots} skeleton={{ count: 1, height: 48 }}>
        {(items) =>
          items.length === 0 ? (
            <p className="muted">
              {canManageFarms
                ? 'Sin lotes. Agregue uno para poder registrar sus nodos.'
                : 'Sin lotes. El administrador del sistema los agrega.'}
            </p>
          ) : (
            <ul className="farm-setup__plots">
              {items.map((plot) => (
                <PlotRow
                  key={plot.name}
                  farmId={farm.id}
                  plot={plot}
                  nodes={nodes.filter((node) => node.lot === plot.name)}
                  editing={adding}
                  canEditPlot={canManageFarms}
                  onEditPlot={() => setAdding(`plot:${plot.name}`)}
                  onEditNode={setAdding}
                  onDelete={() => removePlot(plot.name)}
                  deleting={deletePlot.isPending}
                />
              ))}
            </ul>
          )
        }
      </QueryState>
    </li>
  );
}
