import { Line } from '@react-three/drei';

import { SceneHtml } from './SceneHtml';

/** Centro de un contorno, para poner el nombre del lote. */
function centroid(points) {
  const total = points.reduce((sum, [x, y, z]) => [sum[0] + x, sum[1] + y, sum[2] + z], [0, 0, 0]);
  return total.map((value) => value / points.length);
}

/** Nombre que se muestra junto a cada punto levantado si no tiene uno propio. */
const POINT_LABELS = { valve: 'Válvula', node_site: 'Sitio de nodo', landmark: 'Referencia' };

/**
 * Marca de un punto levantado: una válvula es una caja baja sobre la tubería; un sitio de
 * nodo, una estaca; una referencia, solo su nombre.
 */
function SurveyPoint({ point, showLabels, palette }) {
  const label = point.name ?? POINT_LABELS[point.kind];
  return (
    <group position={[point.x, point.y, point.z]}>
      {point.kind === 'valve' && (
        <mesh position={[0, 0.4, 0]} castShadow>
          <boxGeometry args={[0.9, 0.8, 0.9]} />
          <meshStandardMaterial color={palette.pipe} roughness={0.6} />
        </mesh>
      )}
      {point.kind === 'node_site' && (
        <mesh position={[0, 0.9, 0]} castShadow>
          <cylinderGeometry args={[0.12, 0.12, 1.8, 6]} />
          <meshStandardMaterial color={palette.trunk} roughness={0.9} />
        </mesh>
      )}
      {showLabels && (point.kind !== 'valve' || point.name) && (
        <SceneHtml position={[0, 3, 0]} zIndex={5}>
          <span className="scene-tag">{label}</span>
        </SceneHtml>
      )}
    </group>
  );
}

/**
 * Lo construido en la finca: el camino de entrada, el tanque y la caseta de bombeo de donde
 * sale el riego, el lindero, el límite y nombre de cada lote y los puntos levantados
 * (válvulas, sitios de nodo, referencias). Un lote estimado se dibuja punteado; uno
 * levantado, con línea continua.
 *
 * @param {{
 *   layout: ReturnType<typeof import('@/lib/farmLayout').buildFarmLayout>,
 *   showLots: boolean,
 *   showLabels: boolean,
 *   palette: Record<string, import('three').Color>,
 * }} props
 */
export function FarmStructures({ layout, showLots, showLabels, palette }) {
  const { tank } = layout;
  const lotLine = layout.estimated.lots
    ? { dashed: true, dashSize: 3, gapSize: 2, lineWidth: 0.35 }
    : { lineWidth: 0.45 };
  return (
    <group>
      <Line points={layout.road} color={palette.road} lineWidth={5} worldUnits />
      {layout.boundary && (
        <Line points={layout.boundary} color={palette.road} lineWidth={0.8} worldUnits />
      )}
      {layout.points.map((point, index) => (
        <SurveyPoint key={index} point={point} showLabels={showLabels} palette={palette} />
      ))}

      <group position={[tank.x, tank.y, tank.z]}>
        <mesh position={[0, 2, 0]} castShadow receiveShadow>
          <cylinderGeometry args={[2.6, 2.6, 4, 16]} />
          <meshStandardMaterial color={palette.structure} roughness={0.7} />
        </mesh>
        <mesh position={[0, 4.05, 0]}>
          <cylinderGeometry args={[2.3, 2.3, 0.1, 16]} />
          <meshStandardMaterial color={palette.water} roughness={0.2} />
        </mesh>
        <mesh position={[-5, 1.4, 3]} castShadow receiveShadow>
          <boxGeometry args={[4, 2.8, 3.4]} />
          <meshStandardMaterial color={palette.structure} roughness={0.8} />
        </mesh>
        <mesh position={[-5, 3.1, 3]} rotation={[0, 0, 0]} castShadow>
          <coneGeometry args={[3.1, 1.3, 4]} />
          <meshStandardMaterial color={palette.trunk} roughness={0.9} flatShading />
        </mesh>
        {showLabels && (
          <SceneHtml position={[0, 7, 0]} zIndex={10}>
            <span className="scene-tag">Tanque y bombeo</span>
          </SceneHtml>
        )}
      </group>

      {showLots &&
        layout.lots.map((lot) => (
          <group key={lot.key}>
            <Line
              points={lot.outline}
              color={palette.structure}
              worldUnits
              transparent
              opacity={0.85}
              {...lotLine}
            />
            {showLabels && lot.name && (
              <SceneHtml
                position={centroid(lot.outline.slice(0, -1)).map((value, index) =>
                  index === 1 ? value + 9 : value,
                )}
                zIndex={5}
              >
                <span className="scene-tag scene-tag--lot">{lot.name}</span>
              </SceneHtml>
            )}
          </group>
        ))}
    </group>
  );
}
