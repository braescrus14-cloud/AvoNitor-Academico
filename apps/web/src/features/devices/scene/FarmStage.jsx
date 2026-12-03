import { Canvas } from '@react-three/fiber';
import { useMemo, useRef, useState } from 'react';

import { SURVEY_PATH } from '@/app/routes';
import { EmptyState } from '@/components/ui/EmptyState';
import { useAlerts } from '@/hooks/useAlerts';
import { useConsoleData } from '@/hooks/useConsoleData';
import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { useTheme } from '@/hooks/useTheme';
import { countAlertsByNode } from '@/lib/alerts';
import { getSession } from '@/lib/auth/session';
import { useFarmFeatures } from '@/features/survey/api';
import { buildFarmLayout } from '@/lib/farmLayout';
import { canMaintainNodes } from '@/lib/roles';
import { estimatedNote } from '@/lib/surveyLayout';
import { supportsWebGL } from '@/lib/webgl';

import { FieldMap } from '../components/FieldMap';
import { FarmScene } from './FarmScene';
import { NodeHud } from './NodeHud';
import { readScenePalette } from './palette';
import { StageControls } from './StageControls';
import { StageLegend } from './StageLegend';
import { rainAt } from './weather';
import './stage.css';

const NEW_ALERTS = ['new'];
/** Las sombras se activan en pantallas grandes; en celular cuestan batería y cuadros. */
const SHADOWS_QUERY = '(min-width: 1024px)';
const REDUCED_MOTION_QUERY = '(prefers-reduced-motion: reduce)';
const INITIAL_CAMERA = { position: [-150, 120, 190], fov: 42, near: 1, far: 2200 };

const matches = (query) => window.matchMedia?.(query).matches ?? false;

/** Paleta del mapa, que se vuelve a leer si cambia el modo claro u oscuro. */
function useScenePalette() {
  const theme = useTheme();
  const [read, setRead] = useState(() => ({ theme, palette: readScenePalette() }));
  // Los tokens ya cambiaron cuando el modo llega aquí: `data-theme` es lo que los cambia.
  if (read.theme !== theme) setRead({ theme, palette: readScenePalette() });
  return read.palette;
}

/**
 * Mapa 3D de la finca en el centro de la consola. Muestra el instante de la línea de tiempo
 * (en vivo o reproducido): humedad del suelo, lluvia, riegos, nodos y alertas. La finca se
 * dibuja con lo levantado (lindero, lotes, tuberías, hileras); lo que falta se estima y se
 * avisa. Se carga aparte (three.js pesa) y, sin WebGL, cae al croquis 2D.
 */
export function FarmStage() {
  const consoleState = useConsoleData();
  const { timeline, layers, selectedNodeId, selectNode, view, setView, nodeView } = consoleState;
  const { devices, snapshots } = consoleState;
  const { farm, isReady } = useCurrentFarm();
  const newAlerts = useAlerts(NEW_ALERTS).data ?? [];
  // Si el levantamiento no carga, el croquis sigue con lo estimado.
  const features = useFarmFeatures(farm?.id).data;
  const controlsRef = useRef(null);
  const stageRef = useRef(null);
  const palette = useScenePalette();
  const [webgl] = useState(supportsWebGL);
  const [reduceMotion] = useState(() => matches(REDUCED_MOTION_QUERY));
  const [shadows] = useState(() => matches(SHADOWS_QUERY));

  // El croquis solo se rearma si cambia la finca, la ubicación de un nodo o lo levantado, no
  // cada 5 s.
  const placesKey = JSON.stringify({
    farm: farm && { latitude: farm.latitude, longitude: farm.longitude },
    nodes: (devices ?? []).map(({ node_id, name, lot, latitude, longitude }) => ({
      node_id,
      name,
      lot,
      latitude,
      longitude,
    })),
    features: (features ?? []).map(
      ({ kind, name, plot, node, geometry, properties, tree_count }) => ({
        kind,
        name,
        plot,
        node,
        geometry,
        properties,
        tree_count,
      }),
    ),
  });
  const layout = useMemo(() => {
    const places = JSON.parse(placesKey);
    return places.farm ? buildFarmLayout(places.farm, places.nodes, places.features) : null;
  }, [placesKey]);

  // Sin finca no hay qué dibujar: se dice en vez de dejar el escenario cargando para siempre.
  if (isReady && !farm) {
    return (
      <div className="stage stage--empty">
        <EmptyState icon="leaf" message="Aún no hay una finca para dibujar." />
      </div>
    );
  }
  if (!farm || !devices || !layout) {
    return <div className="stage stage--loading" aria-busy="true" />;
  }

  const alertCounts = countAlertsByNode(newAlerts);
  const rainMm = rainAt(consoleState.data.weatherHours, timeline.at);
  const hudDevice = devices.find((device) => device.node_id === nodeView);

  return (
    <div ref={stageRef} className={nodeView ? 'stage is-node-view' : 'stage'}>
      {webgl ? (
        <Canvas shadows={shadows} dpr={[1, 1.75]} camera={INITIAL_CAMERA} className="stage__canvas">
          <FarmScene
            layout={layout}
            snapshots={snapshots}
            alertCounts={alertCounts}
            at={timeline.at}
            rainMm={rainMm}
            layers={layers}
            selectedNodeId={selectedNodeId}
            onSelect={selectNode}
            camera={{
              controlsRef,
              focusRequest: consoleState.focusRequest,
              view,
              nodeView,
            }}
            palette={palette}
            shadows={shadows}
            reduceMotion={reduceMotion}
          />
        </Canvas>
      ) : (
        <div className="stage__fallback">
          <FieldMap
            farm={farm}
            devices={devices}
            selectedNodeId={selectedNodeId ?? undefined}
            onSelect={selectNode}
          />
        </div>
      )}
      <StageLegend
        live={timeline.live}
        at={timeline.at}
        moistureOn={layers.moisture.on && webgl}
        rainMm={rainMm}
        irrigatingNames={snapshots.filter((item) => item.irrigating).map((item) => item.name)}
        estimatedNote={webgl ? estimatedNote(layout.estimated, Boolean(features?.length)) : null}
        editTo={canMaintainNodes(getSession()?.user) ? SURVEY_PATH : null}
      />
      <StageControls
        controlsRef={controlsRef}
        view={view}
        onViewChange={setView}
        stageRef={stageRef}
        reduceMotion={reduceMotion}
        canNavigate={webgl}
      />
      {hudDevice && (
        <NodeHud
          device={hudDevice}
          snapshot={snapshots.find((item) => item.node_id === nodeView)}
          live={timeline.live}
          at={timeline.at}
          onClose={() => {
            consoleState.closeNodeView();
            selectNode(nodeView);
          }}
        />
      )}
    </div>
  );
}
