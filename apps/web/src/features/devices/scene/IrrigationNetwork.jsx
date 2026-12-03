import { Line } from '@react-three/drei';
import { useFrame } from '@react-three/fiber';
import { useLayoutEffect, useMemo, useRef } from 'react';
import { Object3D, SphereGeometry } from 'three';

/** Velocidad a la que corren las marcas del agua por la tubería (m/s de la escena). */
const FLOW_SPEED = 7;
/** Una gota visible cada tantos árboles: suficiente para leer «está regando» sin saturar. */
const DRIP_EVERY = 2;
const dummy = new Object3D();
const dropGeometry = new SphereGeometry(0.22, 6, 4);

/** Tuberías de una red: principales y mangueras de goteo, con el agua corriendo si riega. */
function LotPipes({ pipe, irrigating, opacity, palette, reduceMotion }) {
  const lines = useRef([]);
  useFrame((_, delta) => {
    if (!irrigating || reduceMotion) return;
    lines.current.forEach((line) => {
      if (line) line.material.dashOffset -= delta * FLOW_SPEED;
    });
  });
  const color = irrigating ? palette.water : palette.pipe;
  const common = {
    color,
    transparent: opacity < 1,
    opacity,
    dashed: irrigating,
    dashSize: 2.4,
    gapSize: 1.4,
    worldUnits: true,
  };
  return (
    <group>
      {pipe.mains.map((points, index) => (
        <Line
          key={`main-${index}`}
          ref={(line) => {
            lines.current[index] = line;
          }}
          points={points}
          lineWidth={irrigating ? 0.7 : 0.45}
          {...common}
        />
      ))}
      {pipe.laterals.map((points, index) => (
        <Line
          key={`lateral-${index}`}
          ref={(line) => {
            lines.current[pipe.mains.length + index] = line;
          }}
          points={points}
          lineWidth={irrigating ? 0.32 : 0.18}
          {...common}
        />
      ))}
    </group>
  );
}

/** Gotas que suben y bajan junto a cada árbol del lote mientras corre el agua. */
function Drips({ trees, palette, reduceMotion }) {
  const mesh = useRef(null);
  const drops = useMemo(() => trees.filter((_, index) => index % DRIP_EVERY === 0), [trees]);

  useLayoutEffect(() => {
    drops.forEach((tree, index) => {
      dummy.position.set(tree.x + 0.9, tree.y + 0.3, tree.z + 0.4);
      dummy.updateMatrix();
      mesh.current.setMatrixAt(index, dummy.matrix);
    });
    mesh.current.instanceMatrix.needsUpdate = true;
  }, [drops]);

  useFrame(({ clock }) => {
    if (reduceMotion) return;
    const time = clock.getElapsedTime();
    drops.forEach((tree, index) => {
      const bounce = (time * 1.8 + index * 0.37) % 1;
      dummy.position.set(tree.x + 0.9, tree.y + 0.25 + bounce * 0.9, tree.z + 0.4);
      dummy.scale.setScalar(1 - bounce * 0.7);
      dummy.updateMatrix();
      mesh.current.setMatrixAt(index, dummy.matrix);
    });
    mesh.current.instanceMatrix.needsUpdate = true;
  });

  return (
    <instancedMesh ref={mesh} args={[dropGeometry, undefined, drops.length]}>
      <meshStandardMaterial
        color={palette.water}
        emissive={palette.water}
        emissiveIntensity={0.6}
      />
    </instancedMesh>
  );
}

/**
 * Red de riego de la finca: del tanque a cada lote y por los surcos. Con la válvula de un
 * nodo abierta (en vivo o en el instante reproducido), el agua corre por su red y gotea
 * junto a los árboles del lote. Las tuberías principales levantadas (`nodeId: null`) son de
 * toda la finca: corren si riega cualquier nodo.
 *
 * @param {{
 *   layout: ReturnType<typeof import('@/lib/farmLayout').buildFarmLayout>,
 *   irrigatingIds: string[],
 *   layer: { on: boolean, opacity: number },
 *   palette: Record<string, import('three').Color>,
 *   reduceMotion: boolean,
 * }} props
 */
export function IrrigationNetwork({ layout, irrigatingIds, layer, palette, reduceMotion }) {
  const lotTrees = useMemo(
    () =>
      layout.pipes.map((pipe) => {
        const nodeIndex = layout.nodes.findIndex((node) => node.node_id === pipe.nodeId);
        return layout.trees.filter((tree) => nodeIndex >= 0 && tree.nodeIndex === nodeIndex);
      }),
    [layout],
  );
  if (!layer.on) return null;
  return (
    <group>
      {layout.pipes.map((pipe, index) => {
        const irrigating =
          pipe.nodeId === null ? irrigatingIds.length > 0 : irrigatingIds.includes(pipe.nodeId);
        return (
          <group key={pipe.nodeId ?? 'shared'}>
            <LotPipes
              pipe={pipe}
              irrigating={irrigating}
              opacity={layer.opacity}
              palette={palette}
              reduceMotion={reduceMotion}
            />
            {irrigating && (
              <Drips trees={lotTrees[index]} palette={palette} reduceMotion={reduceMotion} />
            )}
          </group>
        );
      })}
    </group>
  );
}
