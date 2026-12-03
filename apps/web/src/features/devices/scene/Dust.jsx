import { useFrame } from '@react-three/fiber';
import { useEffect, useMemo, useRef } from 'react';
import { BufferAttribute, BufferGeometry } from 'three';

import { terrainHeight } from '@/lib/farmLayout';
import { seededRandom } from '@/lib/noise';

/** Partículas de polvo sobre un nodo con el suelo del todo reseco. */
const MAX_PER_NODE = 90;
/** Radio alrededor del nodo donde flota el polvo, en metros. */
const RADIUS_M = 24;
/** Altura máxima del polvo sobre el terreno, en metros. */
const HEIGHT_M = 3;
const DRIFT_M = 1.4;
const SEED = 11;

/**
 * Polvo que flota bajo sobre el suelo reseco alrededor de cada nodo: cuanto más seco lo
 * mide el nodo (`dryness`, 0–1, ver `drynessLevel`), más partículas. Con movimiento reducido
 * queda quieto.
 *
 * @param {{
 *   sources: { x: number, z: number, dryness: number }[],
 *   color: import('three').Color,
 *   reduceMotion: boolean,
 * }} props
 */
export function Dust({ sources, color, reduceMotion }) {
  const points = useRef(null);
  const key = sources.map((item) => `${item.x},${item.z},${item.dryness.toFixed(1)}`).join('|');
  const dust = useMemo(() => {
    const random = seededRandom(SEED);
    const base = [];
    for (const item of key ? key.split('|') : []) {
      const [x, z, dryness] = item.split(',').map(Number);
      for (let index = 0; index < Math.round(MAX_PER_NODE * dryness); index += 1) {
        const angle = random() * Math.PI * 2;
        const distance = Math.sqrt(random()) * RADIUS_M;
        const px = x + Math.cos(angle) * distance;
        const pz = z + Math.sin(angle) * distance;
        base.push(px, terrainHeight(px, pz) + 0.3 + random() * HEIGHT_M, pz);
      }
    }
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(new Float32Array(base), 3));
    return { geometry, base };
  }, [key]);
  useEffect(() => () => dust.geometry.dispose(), [dust]);

  useFrame(({ clock }) => {
    if (reduceMotion || !points.current) return;
    const attribute = points.current.geometry.attributes.position;
    const values = attribute.array;
    const time = clock.getElapsedTime();
    for (let index = 0; index < values.length; index += 3) {
      const phase = index * 0.37 + time * 0.35;
      values[index] = dust.base[index] + Math.sin(phase) * DRIFT_M;
      values[index + 1] = dust.base[index + 1] + Math.sin(phase * 1.7) * 0.25;
    }
    attribute.needsUpdate = true;
  });

  if (!dust.base.length) return null;
  return (
    <points ref={points} geometry={dust.geometry}>
      <pointsMaterial color={color} size={0.9} transparent opacity={0.75} depthWrite={false} />
    </points>
  );
}
