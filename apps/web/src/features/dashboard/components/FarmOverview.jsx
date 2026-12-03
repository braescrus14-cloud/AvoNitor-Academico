import { Link } from 'react-router';

import { Icon } from '@/components/ui/Icon';
import { NextRunCountdown } from '@/components/ui/NextRunCountdown';
import { NodeList } from '@/components/ui/NodeList';
import { PanelSection } from '@/components/ui/PanelSection';
import { RecommendationStatus } from '@/components/ui/RecommendationStatus';
import { attentionStatus, connectionStatus, irrigationStatus } from '@/lib/farmStatus';
import { formatDateTime } from '@/lib/format';
import { waterAppliedBetween } from '@/lib/timeline';
import { NODES_PATH } from '@/app/routes';

import { FarmStatus } from './FarmStatus';

/**
 * Pestaña «Resumen» de la finca: el estado de un vistazo (alertas, riego y conexión, del
 * instante que se mira), lo que recomienda el modelo y la lista de nodos.
 *
 * @param {{
 *   farm?: object,
 *   consoleData: ReturnType<typeof import('@/hooks/useConsoleData').useConsoleData>,
 *   newAlerts?: object[],
 *   alertCounts: Record<string, number>,
 *   recommendations?: object[],
 *   nextRunAt?: string,
 * }} props
 */
export function FarmOverview({
  farm,
  consoleData,
  newAlerts,
  alertCounts,
  recommendations = [],
  nextRunAt,
}) {
  const { snapshots, data, timeline, selectedNodeId, selectNode } = consoleData;
  const online = snapshots.filter((item) => item.online).length;
  const irrigating = snapshots.filter((item) => item.irrigating).map((item) => item.name);
  const liters = waterAppliedBetween(data.commands, data.from, timeline.at);
  const names = Object.fromEntries(snapshots.map((item) => [item.node_id, item.name]));
  const tiles = [
    { key: 'attention', label: 'Atención', to: '/alertas', ...attentionStatus(newAlerts) },
    {
      key: 'irrigation',
      label: 'Riego',
      to: '/riego',
      ...irrigationStatus({ irrigating, recommendations, names, liters }),
    },
    { key: 'connection', label: 'Conexión', to: NODES_PATH, ...connectionStatus(snapshots) },
  ];

  return (
    <>
      <PanelSection
        title="Estado"
        meta={timeline.live ? 'En vivo' : formatDateTime(new Date(timeline.at).toISOString())}
      >
        {/* En celular la barra superior no muestra la finca: se dice aquí. */}
        {farm && (
          <p className="farm-status__farm">
            <strong>{farm.name}</strong> · {farm.municipality}
          </p>
        )}
        <FarmStatus tiles={tiles} />
      </PanelSection>

      <PanelSection
        title="Modelo de riego"
        action={
          <Link to="/riego" className="link-action">
            Riego <Icon name="arrowRight" size={14} />
          </Link>
        }
      >
        {recommendations.length === 0 ? (
          <p className="muted">El modelo aún no ha generado recomendaciones.</p>
        ) : (
          <ul className="overview-recommendations">
            {recommendations.map((item) => (
              <li key={item.id}>
                <span>{names[item.node_id] ?? item.node_id}</span>
                <RecommendationStatus recommended={item.irrigation_recommended} />
              </li>
            ))}
          </ul>
        )}
        <NextRunCountdown nextRunAt={nextRunAt} />
      </PanelSection>

      <PanelSection title="Nodos" meta={`${online} de ${snapshots.length} en línea`}>
        <NodeList
          snapshots={snapshots}
          selectedNodeId={selectedNodeId}
          onSelect={selectNode}
          alertCounts={alertCounts}
        />
      </PanelSection>
    </>
  );
}
