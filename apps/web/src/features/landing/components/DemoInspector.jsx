import { NodeList } from '@/components/ui/NodeList';
import { PanelSection } from '@/components/ui/PanelSection';
import { RecommendationStatus } from '@/components/ui/RecommendationStatus';
import { StatGrid } from '@/components/ui/StatGrid';
import { useConsole } from '@/hooks/useConsole';
import { countAlertsByNode } from '@/lib/alerts';
import { formatDateTime, formatNumber } from '@/lib/format';
import { waterAppliedBetween } from '@/lib/timeline';

/**
 * Panel lateral de la consola de demostración, armado como el «Resumen» de la consola real:
 * cifras del instante que se mira, la lista de nodos y la última recomendación del modelo.
 *
 * @param {{
 *   data: ReturnType<typeof import('../demo').useDemoTimeline>,
 *   recommendations: object[],
 * }} props
 */
export function DemoInspector({ data, recommendations }) {
  const { timeline, selectedNodeId, selectNode } = useConsole();
  const { snapshots } = data;
  const online = snapshots.filter((item) => item.online).length;
  const irrigating = snapshots.filter((item) => item.irrigating).length;
  const liters = waterAppliedBetween(data.commands, data.from, timeline.at);
  const pastAlerts = (data.alerts ?? []).filter(
    (alert) => Date.parse(alert.created_at) <= timeline.at,
  );
  const names = Object.fromEntries(snapshots.map((item) => [item.node_id, item.name]));

  return (
    <>
      <PanelSection
        title="Resumen"
        meta={timeline.live ? 'En vivo' : formatDateTime(new Date(timeline.at).toISOString())}
      >
        <StatGrid
          items={[
            { label: 'En línea', value: `${online}/${snapshots.length}`, note: 'nodos' },
            {
              label: 'Regando',
              value: irrigating,
              note: irrigating === 1 ? 'válvula abierta' : 'válvulas abiertas',
            },
            {
              label: 'Agua',
              value: formatNumber(liters, 0),
              unit: 'L',
              note: 'en la ventana',
              tone: 'humidity',
            },
          ]}
        />
      </PanelSection>

      <PanelSection title="Nodos" meta={`${online} de ${snapshots.length} en línea`}>
        <NodeList
          snapshots={snapshots}
          selectedNodeId={selectedNodeId}
          onSelect={(nodeId) => selectNode(nodeId, { focus: false })}
          alertCounts={countAlertsByNode(pastAlerts.filter((alert) => alert.status !== 'resolved'))}
        />
      </PanelSection>

      {recommendations.length > 0 && (
        <PanelSection title="Modelo de riego" meta="Última recomendación">
          <ul className="demo-recommendations">
            {recommendations.map((item) => (
              <li key={item.id}>
                <span>{names[item.node_id] ?? item.node_id}</span>
                <RecommendationStatus recommended={item.irrigation_recommended} />
              </li>
            ))}
          </ul>
        </PanelSection>
      )}
    </>
  );
}
