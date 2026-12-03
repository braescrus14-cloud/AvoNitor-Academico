import { useState } from 'react';

import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { useFarms } from '@/hooks/useFarms';
import { LIVE_REFRESH_MS } from '@/lib/live';

import { useKitCatalog, useNodeKits, useSensorHealth } from './api';
import { KitCatalog } from './components/KitCatalog';
import { NodeKitCard } from './components/NodeKitCard';
import { SensorHealthGrid } from './components/SensorHealthGrid';
import './system.css';

const VIEWS = [
  { value: 'health', label: 'Salud', icon: 'activity' },
  { value: 'kits', label: 'Kit por nodo', icon: 'layers' },
  { value: 'catalog', label: 'Catálogo', icon: 'chip' },
];
const DESCRIPTIONS = {
  health: `Si cada nodo y cada sensor está mandando datos. Se actualiza cada ${LIVE_REFRESH_MS / 1000} s.`,
  kits: 'Qué sensores lleva cada nodo. El kit documenta el hardware: cambiarlo no reconfigura el nodo.',
  catalog: 'Componentes que puede llevar un nodo, con las especificaciones del firmware.',
};
const NO_NODES = 'No hay nodos registrados todavía: aquí aparecerán al darlos de alta.';

/**
 * Sistema › Sensores, en tres vistas: la salud de cada nodo (si llegan las lecturas y en qué
 * estado está cada sensor), el kit de sensores de cada nodo, que el administrador define, y
 * el catálogo de componentes con sus especificaciones.
 */
export function SensorsPage() {
  const [view, setView] = useState('health');

  return (
    <>
      <PageHeader
        eyebrow="Sistema"
        title="Sensores"
        description="La salud de cada nodo, los sensores que lleva y el catálogo de componentes."
      />
      <div className="sensors-toolbar">
        <SegmentedControl label="Vista" options={VIEWS} value={view} onChange={setView} />
        <p className="muted">{DESCRIPTIONS[view]}</p>
      </div>
      {view === 'health' && <HealthView />}
      {view === 'kits' && <KitsView />}
      {view === 'catalog' && <CatalogView />}
    </>
  );
}

function HealthView() {
  const health = useSensorHealth();
  return (
    <QueryState
      query={health}
      isEmpty={(nodes) => nodes.length === 0}
      emptyMessage={NO_NODES}
      emptyIcon="chip"
      skeleton={{ count: 2, height: 320 }}
    >
      {(nodes) => <SensorHealthGrid nodes={nodes} />}
    </QueryState>
  );
}

function KitsView() {
  const kits = useNodeKits();
  const catalog = useKitCatalog();
  const farms = useFarms();
  const farmName = (farmId) => farms.data?.find((farm) => farm.id === farmId)?.name;
  return (
    <QueryState query={catalog} skeleton={{ count: 2, height: 260 }}>
      {(components) => (
        <QueryState
          query={kits}
          isEmpty={(nodes) => nodes.length === 0}
          emptyMessage={NO_NODES}
          emptyIcon="chip"
          skeleton={{ count: 2, height: 260 }}
        >
          {(nodes) => (
            <div className="grid-cards">
              {nodes.map((kit) => (
                <NodeKitCard
                  key={`${kit.farm_id}/${kit.node_id}`}
                  kit={kit}
                  catalog={components}
                  farmName={farmName(kit.farm_id)}
                />
              ))}
            </div>
          )}
        </QueryState>
      )}
    </QueryState>
  );
}

function CatalogView() {
  const catalog = useKitCatalog();
  return (
    <QueryState query={catalog} skeleton={{ count: 3, height: 240 }}>
      {(components) => <KitCatalog catalog={components} />}
    </QueryState>
  );
}
