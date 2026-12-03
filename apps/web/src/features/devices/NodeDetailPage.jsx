import { useState } from 'react';
import { Link, useLocation } from 'react-router';

import { EmptyState } from '@/components/ui/EmptyState';
import { Icon } from '@/components/ui/Icon';
import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { TrendCard } from '@/components/ui/TrendCard';
import { useDevices } from '@/hooks/useDevices';
import { getSession } from '@/lib/auth/session';
import { humidityChart, soilChart, temperatureChart } from '@/lib/consoleCharts';
import { kitStateOf } from '@/lib/nodeKit';
import { isSystemAdmin } from '@/lib/roles';
import { NODES_PATH } from '@/app/routes';

import { NodePartPanel } from './components/NodePartPanel';
import { SoilCalibrationCard } from './components/SoilCalibrationCard';
import { NodeKitInteractive } from './kit/NodeKitInteractive';
import { DEFAULT_PART, NODE_PARTS } from './kit/nodeParts';
import { NODE_STATUS_DISPLAY } from './nodeStatus';
import './devices.css';

/**
 * Ficha de un nodo (`/nodos/ficha`, docs/diseno/pantallas.md §6.1): su kit en
 * grande, donde cada pieza se toca para ver su sensor o actuador, y sus variables de las
 * últimas 24 h. Un nodo que no existe o es de otra finca dice que no se encontró.
 */
export function NodeDetailPage() {
  // El nodo llega en el estado de la navegación (`nodeDetailLink`), no en la dirección.
  const nodeId = useLocation().state?.nodeId;
  const devices = useDevices();
  const [part, setPart] = useState(DEFAULT_PART);
  const device = devices.data?.find((item) => item.node_id === nodeId);

  return (
    <QueryState query={devices} skeleton={{ count: 2, height: 320 }}>
      {() =>
        device ? (
          <NodeDetail device={device} part={part} onPart={setPart} />
        ) : (
          <>
            <BackLink />
            <EmptyState
              icon="chip"
              message={
                nodeId
                  ? 'No se encontró este nodo en la finca que está viendo.'
                  : 'Elija un nodo en Nodos para ver su ficha.'
              }
            />
          </>
        )
      }
    </QueryState>
  );
}

function BackLink() {
  return (
    <Link to={NODES_PATH} className="link-action node-detail-back">
      <Icon name="chevronLeft" size={16} /> Nodos
    </Link>
  );
}

function NodeDetail({ device, part, onPart }) {
  const state = kitStateOf(device);
  const status = NODE_STATUS_DISPLAY[state.status];
  return (
    <>
      <BackLink />
      <PageHeader
        eyebrow={device.name === device.node_id ? device.lot : `${device.lot} · ${device.node_id}`}
        title={device.name}
        description="Toque una pieza del kit para ver qué mide y cómo está."
      >
        <StatusBadge tone={status.tone} icon={status.icon} pulse={state.status === 'online'}>
          {status.label}
        </StatusBadge>
      </PageHeader>

      <div className="node-detail-layout">
        <NodeKitInteractive
          state={state}
          part={part}
          onPart={onPart}
          label={`Kit de ${device.name}, con ${NODE_PARTS.find((item) => item.key === part).label.toLowerCase()} resaltado.`}
        />
        <div className="stack">
          <SegmentedControl
            label="Pieza del kit"
            options={NODE_PARTS.map(({ key, label, icon }) => ({ value: key, label, icon }))}
            value={part}
            onChange={onPart}
          />
          <NodePartPanel device={device} part={part} />
          {part === 'soil' && (
            <SoilCalibrationCard
              nodeId={device.node_id}
              isAdmin={isSystemAdmin(getSession()?.user)}
            />
          )}
        </div>
      </div>

      <TrendCard
        title={`Variables de ${device.name}`}
        description="Una gráfica por variable del nodo. Debajo, el valor de ahora, cuánto cambió en la ventana y su mínimo, promedio y máximo."
        charts={(timeline) => {
          const only = timeline.nodes.filter((node) => node.node_id === device.node_id);
          return [
            soilChart(timeline, only),
            temperatureChart(timeline, only),
            humidityChart(timeline, only),
          ];
        }}
      />
    </>
  );
}
