import { useEffect, useMemo } from 'react';
import { BufferAttribute, BufferGeometry } from 'three';

import { terrainHeight } from '@/lib/farmLayout';
import { seededRandom } from '@/lib/noise';

/** Grietas alrededor de un nodo con el suelo del todo reseco. */
const MAX_PER_NODE = 70;
/** Radio alrededor del nodo donde se agrieta el suelo, en metros. */
const RADIUS_M = 26;
/** Cada grieta es un trazo quebrado de estos tramos, de 0,8 a 2,2 m cada uno. */
const SEGMENTS = 6;
const SEGMENT_M = [0.8, 2.2];
/** Probabilidad de que un tramo abra una rama, como en el barro que se seca. */
const BRANCH_CHANCE = 0.3;
/** Las grietas van apenas sobre el terreno para que no parpadeen con él. */
const LIFT_M = 0.06;
const SEED = 19;

/** Segmentos de una grieta que nace en `(x, z)` (pares de puntos, para `lineSegments`). */
function crack(x, z, random, out, depth = 0) {
  let angle = random() * Math.PI * 2;
  let [px, pz] = [x, z];
  for (let step = 0; step < SEGMENTS - depth * 2; step += 1) {
    angle += (random() - 0.5) * 1.1;
    const length = SEGMENT_M[0] + random() * (SEGMENT_M[1] - SEGMENT_M[0]);
    const [nx, nz] = [px + Math.cos(angle) * length, pz + Math.sin(angle) * length];
    out.push(px, terrainHeight(px, pz) + LIFT_M, pz, nx, terrainHeight(nx, nz) + LIFT_M, nz);
    if (depth === 0 && random() < BRANCH_CHANCE) crack(nx, nz, random, out, 1);
    [px, pz] = [nx, nz];
  }
}

/**
 * Suelo agrietado alrededor de cada nodo: cuanto más seco lo mide (`dryness`, 0–1, ver
 * `drynessLevel`), más grietas. Son trazos finos y quebrados que se ven de cerca; de lejos,
 * el terreno ya se oscurece en esa zona (Terrain).
 *
 * @param {{
 *   sources: { x: number, z: number, dryness: number }[],
 *   color: import('three').Color,
 * }} props
 */
export function SoilCracks({ sources, color }) {
  const key = sources.map((item) => `${item.x},${item.z},${item.dryness.toFixed(1)}`).join('|');
  const geometry = useMemo(() => {
    const random = seededRandom(SEED);
    const segments = [];
    for (const item of key ? key.split('|') : []) {
      const [x, z, dryness] = item.split(',').map(Number);
      for (let index = 0; index < Math.round(MAX_PER_NODE * dryness); index += 1) {
        const angle = random() * Math.PI * 2;
        const distance = Math.sqrt(random()) * RADIUS_M;
        crack(x + Math.cos(angle) * distance, z + Math.sin(angle) * distance, random, segments);
      }
    }
    const lines = new BufferGeometry();
    lines.setAttribute('position', new BufferAttribute(new Float32Array(segments), 3));
    return lines;
  }, [key]);
  useEffect(() => () => geometry.dispose(), [geometry]);

  if (!geometry.attributes.position.count) return null;
  return (
    <lineSegments geometry={geometry}>
      <lineBasicMaterial color={color} transparent opacity={0.85} />
    </lineSegments>
  );
}
