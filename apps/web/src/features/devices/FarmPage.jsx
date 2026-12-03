import { Link, useNavigate } from 'react-router';

import { Button } from '@/components/ui/Button';
import { Icon } from '@/components/ui/Icon';
import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { useAlerts } from '@/hooks/useAlerts';
import { useConsole } from '@/hooks/useConsole';
import { useDevices } from '@/hooks/useDevices';
import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { useFarms } from '@/hooks/useFarms';
import { countAlertsByNode } from '@/lib/alerts';
import { getSession } from '@/lib/auth/session';
import { canMaintainNodes } from '@/lib/roles';
import { PH_PATH, nodeDetailLink } from '@/app/routes';

import { MapLink } from './components/MapLink';
import { NodeComparison } from './components/NodeComparison';
import { NodeSheetCard } from './components/NodeSheetCard';
import { NodeKitSprite } from './kit/NodeKitSprite';
import './devices.css';

/** Alertas que aún piden atención: las que se cuentan en la tarjeta de cada nodo. */
const ACTIVE_ALERTS = ['new', 'seen'];

/**
 * Nodos (docs/diseno/pantallas.md, sección 6): la planilla de los nodos de la finca, cada uno
 * con su kit dibujado en vivo (conexión, humedad del suelo, riego) y lo esencial de un
 * vistazo, y la comparación de sus variables en la ventana que se elija (1 h a 7 días), una
 * variable a la vez. Desde cada tarjeta se abre el nodo en el mapa 3D de la consola o su
 * «vista del nodo».
 */
export function FarmPage() {
  const navigate = useNavigate();
  const farms = useFarms();
  const devices = useDevices();
  const { selectNode, openNodeView } = useConsole();
  const alertCounts = countAlertsByNode(useAlerts(ACTIVE_ALERTS).data);
  const { farm } = useCurrentFarm();
  const online = devices.data?.filter((device) => device.online).length ?? 0;
  // El administrador del sistema y el técnico de mantenimiento usan Sistema › Fincas y nodos:
  // a ellos se les dice dónde; a un agricultor, a quién pedirlo.
  const maintainsNodes = canMaintainNodes(getSession()?.user);
  const hasNodes = (devices.data?.length ?? 0) > 0;

  function showOnMap(nodeId) {
    selectNode(nodeId);
    navigate('/');
  }

  function showNodeView(nodeId) {
    openNodeView(nodeId);
    navigate('/');
  }

  return (
    <>
      <PageHeader
        eyebrow={farm ? `${farm.name} · ${farm.municipality}` : 'Finca'}
        title="Nodos"
        description="Cada nodo con su kit en vivo: si está conectado, qué miden sus sensores y si está regando."
      >
        {hasNodes && (
          <Link to={PH_PATH} className="button button--secondary button--md">
            <Icon name="flask" size={18} /> Registrar pH
          </Link>
        )}
      </PageHeader>

      <NodeKitSprite />
      <QueryState
        query={farms}
        isEmpty={(items) => items.length === 0}
        emptyMessage={
          maintainsNodes
            ? 'Aún no hay fincas. Se dan de alta en Sistema › Fincas y nodos.'
            : 'Su usuario aún no tiene una finca asignada. Pídasela a la coordinación.'
        }
        skeleton={{ height: 120 }}
      >
        {() => (
          <QueryState
            query={devices}
            isEmpty={(items) => items.length === 0}
            emptyMessage={
              maintainsNodes
                ? 'No hay nodos registrados. Se agregan en Sistema › Fincas y nodos.'
                : 'No hay nodos registrados. La coordinación los da de alta.'
            }
            emptyIcon="chip"
            skeleton={{ count: 2, height: 420 }}
          >
            {(items) => (
              <section className="stack" aria-labelledby="farm-nodes-title">
                <div className="node-sheet-summary">
                  <h2 id="farm-nodes-title" className="section-title">
                    {online} de {items.length} {items.length === 1 ? 'nodo' : 'nodos'} en línea
                  </h2>
                  {farm && <MapLink latitude={farm.latitude} longitude={farm.longitude} />}
                </div>
                <div className="node-sheet-grid">
                  {items.map((device) => (
                    <NodeSheetCard
                      key={device.node_id}
                      device={device}
                      alertCount={alertCounts[device.node_id] ?? 0}
                    >
                      <Link
                        {...nodeDetailLink(device.node_id)}
                        className="button button--primary button--sm"
                      >
                        <Icon name="chip" size={16} /> Ficha del nodo
                      </Link>
                      <Button
                        variant="secondary"
                        size="sm"
                        icon="mountain"
                        onClick={() => showOnMap(device.node_id)}
                      >
                        Ver en el mapa 3D
                      </Button>
                      <Button
                        variant="secondary"
                        size="sm"
                        icon="video"
                        onClick={() => showNodeView(device.node_id)}
                      >
                        Vista del nodo
                      </Button>
                    </NodeSheetCard>
                  ))}
                </div>
              </section>
            )}
          </QueryState>
        )}
      </QueryState>

      <NodeComparison />
    </>
  );
}
