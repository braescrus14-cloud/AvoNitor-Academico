import { useState } from 'react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { NodeSelect } from '@/components/ui/NodeSelect';
import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { TrendCard } from '@/components/ui/TrendCard';
import { useConsole } from '@/hooks/useConsole';
import { useFarmTimeline } from '@/hooks/useFarmTimeline';
import { useLatestRecommendations } from '@/hooks/useLatestRecommendations';
import { soilChart, valveChart, waterChart } from '@/lib/consoleCharts';
import { errorReason } from '@/lib/api/client';
import { getSession } from '@/lib/auth/session';
import { isSystemAdmin } from '@/lib/roles';
import { pumpOfNode } from '@/lib/water';

import {
  useDeleteHandWatering,
  useHandWaterings,
  useIrrigationCommands,
  usePumps,
  useIrrigationStatus,
  useSendIrrigationCommand,
  useUpdateIrrigationSettings,
} from './api';
import { startNotice, stopNotice } from './commandNotices';
import { CommandHistory } from './components/CommandHistory';
import { HandWateringForm } from './components/HandWateringForm';
import { ManualStart } from './components/ManualStart';
import { ModelDecisionCard } from './components/ModelDecisionCard';
import { PumpForm } from './components/PumpForm';
import { PumpPanel } from './components/PumpPanel';
import { ValveCard } from './components/ValveCard';
import { WaterCard } from './components/WaterCard';
import { WaterHistory } from './components/WaterHistory';
import { irrigationLog } from './handWatering';
import './irrigation.css';

/**
 * Riego por bomba (docs/diseno/pantallas.md, sección 4). Arriba, la bomba (si la finca tiene
 * varias) y el nodo; enseguida, siempre a la vista, lo que decide el modelo de riego. Luego
 * la válvula del nodo con su encendido manual y la bomba que la alimenta: el agua que queda
 * en su fuente, el contador de litros y su histórico por día. Abajo, las órdenes y las
 * gráficas de las últimas 24 h. En el registro también se anota un riego hecho a mano (sin la
 * válvula), para que la subida del suelo no parezca una falla del sensor. El nodo elegido es el mismo de la consola. El administrador
 * da de alta y cambia las bombas aquí mismo (la API lo exige: 403 a los demás).
 */
export function IrrigationPage() {
  const { selectedNodeId, selectNode } = useConsole();
  const data = useFarmTimeline('24h');
  const recommendations = useLatestRecommendations();
  const pumps = usePumps();
  // `null`, o la bomba que se edita: «new» para un alta.
  const [editingPump, setEditingPump] = useState(null);
  const [handFormOpen, setHandFormOpen] = useState(false);
  const isAdmin = isSystemAdmin(getSession()?.user);
  const pumpList = pumps.data ?? [];
  // Manda el nodo elegido, tenga bomba o no: su válvula siempre se tiene que poder apagar.
  const node = data.nodes.find((item) => item.node_id === selectedNodeId) ?? data.nodes[0];
  const nodeId = node?.node_id;
  const nodePump = pumpOfNode(pumpList, nodeId);
  // El selector muestra los nodos de esa bomba y los que no tienen. A los de otra bomba se
  // llega eligiéndola arriba.
  const nodes = nodePump
    ? data.nodes.filter((item) => [nodePump, null].includes(pumpOfNode(pumpList, item.node_id)))
    : data.nodes;
  const pumpsInUse = pumpList.filter((item) =>
    data.nodes.some(({ node_id }) => item.node_ids.includes(node_id)),
  );
  // El formulario es de la bomba que se abrió, no de la del nodo que se mire después.
  const editedPump = pumpList.find((item) => item.id === editingPump);
  const showPumpForm = editingPump === 'new' || Boolean(editedPump);
  // A una bomba sin nodos no se llega por un nodo: lleva su propio botón.
  const unassignedPumps = pumpList.filter((item) => !pumpsInUse.includes(item));
  // La franja de 24 h muestra toda la bomba: el agua sale de ella para todos sus nodos.
  const stripNodes = nodePump
    ? data.nodes.filter((item) => nodePump.node_ids.includes(item.node_id))
    : node
      ? [node]
      : [];

  const status = useIrrigationStatus(nodeId);
  const commands = useIrrigationCommands(nodeId);
  const handWaterings = useHandWaterings(nodeId);
  const deleteHandWatering = useDeleteHandWatering();
  const sendCommand = useSendIrrigationCommand(nodeId);
  const updateSettings = useUpdateIrrigationSettings(nodeId);
  const recommendation = recommendations.data?.find((item) => item.node_id === nodeId);
  const notifyError = (error) =>
    toast.error('No se pudo aplicar el cambio', { description: errorReason(error) });

  function start(durationS) {
    sendCommand.mutate(
      { action: 'start', duration_s: durationS },
      {
        onSuccess: () => {
          const endsAt = new Date(Date.now() + durationS * 1000).toISOString();
          const notice = startNotice(endsAt);
          toast.success(notice.title, { description: notice.description });
        },
        onError: notifyError,
      },
    );
  }

  function stop() {
    sendCommand.mutate(
      { action: 'stop' },
      {
        onSuccess: () => {
          const notice = stopNotice();
          toast.success(notice.title, { description: notice.description });
        },
        onError: notifyError,
      },
    );
  }

  function removeHandWatering(wateringId) {
    deleteHandWatering.mutate(wateringId, {
      onSuccess: () => toast.success('Riego a mano borrado'),
      onError: notifyError,
    });
  }

  function toggleAutomatic(enabled) {
    updateSettings.mutate(
      { automatic_mode: enabled },
      {
        onSuccess: () =>
          toast.success(enabled ? 'Modo automático activado' : 'Modo automático desactivado'),
        onError: notifyError,
      },
    );
  }

  // Botones de la administración al pie de la tarjeta de la bomba, no sueltos debajo.
  const pumpAdmin = isAdmin && !showPumpForm && (
    <div className="pump-admin">
      {nodePump && (
        <Button variant="ghost" size="sm" icon="waves" onClick={() => setEditingPump(nodePump.id)}>
          Cambiar bomba
        </Button>
      )}
      {unassignedPumps.map((item) => (
        <Button
          key={item.id}
          variant="ghost"
          size="sm"
          icon="waves"
          onClick={() => setEditingPump(item.id)}
        >
          Cambiar {item.name}
        </Button>
      ))}
      <Button variant="secondary" size="sm" icon="plus" onClick={() => setEditingPump('new')}>
        Nueva bomba
      </Button>
    </div>
  );

  return (
    <>
      <PageHeader
        eyebrow="Control de riego"
        title="Riego"
        description="Abra la válvula con un tiempo seguro o deje que el modelo decida. El estado se actualiza en vivo."
      >
        {nodes.length > 0 && (
          <NodeSelect
            nodes={nodes}
            value={nodeId}
            onChange={(id) => selectNode(id, { focus: false })}
          />
        )}
      </PageHeader>

      {pumpsInUse.length > 1 && (
        <SegmentedControl
          label="Bomba"
          options={pumpsInUse.map((item) => ({ value: item.id, label: item.name, icon: 'waves' }))}
          value={nodePump?.id}
          onChange={(id) => {
            const next = pumpsInUse.find((item) => item.id === id);
            const first = data.nodes.find((item) => next.node_ids.includes(item.node_id));
            selectNode(first.node_id, { focus: false });
          }}
        />
      )}

      {data.nodes.length === 0 && !data.isLoading ? (
        <Card>
          <p className="muted">No hay nodos registrados para controlar el riego.</p>
        </Card>
      ) : (
        <QueryState query={status} skeleton={{ count: 2, height: 260 }}>
          {(statusData) => (
            <div className="stack">
              <ModelDecisionCard
                automatic={statusData.automatic_mode}
                onAutomaticChange={toggleAutomatic}
                isSaving={updateSettings.isPending}
                recommendation={recommendation}
              />
              <div className="irrigation-layout">
                <div className="irrigation-layout__valve">
                  <ValveCard status={statusData} isStopping={sendCommand.isPending} onStop={stop}>
                    <ManualStart
                      maxDurationS={statusData.max_duration_s}
                      disabled={!statusData.online}
                      isPending={sendCommand.isPending}
                      onStart={start}
                      rain={{
                        probabilityPct: statusData.rain_probability_pct,
                        blocks: statusData.rain_blocks_irrigation,
                      }}
                    />
                  </ValveCard>
                  <WaterCard litersToday={statusData.water_today_l} />
                </div>
                {showPumpForm ? (
                  <Card
                    eyebrow="Administración"
                    title={editingPump === 'new' ? 'Nueva bomba' : `Cambiar ${editedPump.name}`}
                  >
                    <PumpForm
                      key={editingPump}
                      pump={editedPump}
                      nodeId={nodeId}
                      nodes={data.nodes}
                      onDone={() => setEditingPump(null)}
                    />
                  </Card>
                ) : nodePump ? (
                  <PumpPanel
                    // Otra bomba, otro formulario: los litros escritos no se le registran.
                    key={nodePump.id}
                    pump={nodePump}
                    nodeNames={data.nodes
                      .filter((item) => nodePump.node_ids.includes(item.node_id))
                      .map((item) => item.name)}
                    footer={pumpAdmin}
                  />
                ) : !pumps.data ? (
                  <QueryState query={pumps}>{() => null}</QueryState>
                ) : (
                  <Card eyebrow="Bomba" title="Este nodo no tiene bomba">
                    <p className="muted">
                      Sin bomba no se ve el agua de la fuente ni el histórico de litros.
                      {isAdmin ? '' : ' La administración la da de alta desde esta pantalla.'}
                    </p>
                    {pumpAdmin}
                  </Card>
                )}
              </div>
              {nodePump && (
                <Card className="water-history-card" eyebrow={`Agua de ${nodePump.name}`}>
                  <WaterHistory key={nodePump.id} pumpId={nodePump.id} />
                </Card>
              )}
              <Card
                eyebrow="Registro"
                title={`Riegos de ${node?.name ?? 'este nodo'}`}
                action={
                  !handFormOpen && (
                    <Button
                      variant="secondary"
                      size="sm"
                      icon="plus"
                      onClick={() => setHandFormOpen(true)}
                    >
                      Registrar riego a mano
                    </Button>
                  )
                }
              >
                {handFormOpen && (
                  <HandWateringForm
                    key={nodeId}
                    nodeId={nodeId}
                    nodeName={node?.name ?? 'este nodo'}
                    onDone={() => setHandFormOpen(false)}
                  />
                )}
                {handWaterings.isError && (
                  <p role="alert">
                    No se pudieron cargar los riegos anotados a mano. Los riegos por válvula se ven
                    igual; recargue la página para intentarlo de nuevo.
                  </p>
                )}
                <QueryState
                  query={commands}
                  isEmpty={(items) =>
                    items.length === 0 && handWaterings.isSuccess && handWaterings.data.length === 0
                  }
                  emptyMessage="Aún no hay riegos registrados."
                  emptyIcon="history"
                  skeleton={{ count: 3, height: 64 }}
                >
                  {(items) => (
                    <CommandHistory
                      entries={irrigationLog(items, handWaterings.data ?? [])}
                      isAdmin={isAdmin}
                      isDeleting={deleteHandWatering.isPending}
                      onDeleteHandWatering={removeHandWatering}
                    />
                  )}
                </QueryState>
              </Card>
            </div>
          )}
        </QueryState>
      )}

      <TrendCard
        title={
          nodePump
            ? `${nodePump.name}: suelo, válvulas y agua`
            : `Suelo, válvula y agua${node ? ` · ${node.name}` : ''}`
        }
        description="Si el suelo se secó, si la válvula abrió y cuánta agua salió, en la misma ventana. Arriba de cada gráfica dice cómo leerla."
        charts={(timeline) => {
          const ids = stripNodes.map((item) => item.node_id);
          const only = timeline.nodes.filter((item) => ids.includes(item.node_id));
          return [
            soilChart(timeline, only),
            valveChart(timeline, only),
            waterChart(
              {
                ...timeline,
                commands: timeline.commands?.filter((item) => ids.includes(item.node_id)),
              },
              nodePump?.name ?? node?.name,
            ),
          ];
        }}
      />
    </>
  );
}
