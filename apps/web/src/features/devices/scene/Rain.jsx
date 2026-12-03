import { useFrame } from '@react-three/fiber';
import { useEffect, useMemo, useRef } from 'react';
import { BufferAttribute, BufferGeometry } from 'three';

import { terrainHeight } from '@/lib/farmLayout';
import { seededRandom } from '@/lib/noise';

/** Gotas con el aguacero completo: se leen como cortina sin cargar el celular. */
const MAX_DROPS = 1600;
/** Las gotas caen desde esta altura sobre el terreno, en metros. */
const FALL_FROM_M = 70;
const DROP_LENGTH_M = 2.6;
const FALL_SPEED_M_S = 34;
/** Inclinación de ejemplo por el viento: metros hacia el este por metro de caída. */
const WIND_SLANT = 0.16;
/** La lluvia cubre la finca y este margen alrededor, para que no se vea su borde. */
const MARGIN_M = 70;
const SEED = 7;

/**
 * Lluvia sobre la finca: trazos que caen inclinados y vuelven a salir arriba al tocar el
 * terreno. Cuántas gotas se ven depende de `level` (0–1, ver `rainLevel`). Con movimiento
 * reducido las gotas quedan quietas: se sigue leyendo que llueve.
 *
 * @param {{
 *   level: number,
 *   bounds: { halfX: number, halfZ: number },
 *   color: import('three').Color,
 *   reduceMotion: boolean,
 * }} props
 */
export function Rain({ level, bounds, color, reduceMotion }) {
  const lines = useRef(null);
  const drops = useMemo(() => {
    const random = seededRandom(SEED);
    const floors = new Float32Array(MAX_DROPS);
    const positions = new Float32Array(MAX_DROPS * 6);
    for (let index = 0; index < MAX_DROPS; index += 1) {
      const x = (random() * 2 - 1) * (bounds.halfX + MARGIN_M);
      const z = (random() * 2 - 1) * (bounds.halfZ + MARGIN_M);
      floors[index] = terrainHeight(x, z);
      positions.set([x, floors[index] + random() * FALL_FROM_M, z], index * 6);
      positions.set([x - DROP_LENGTH_M * WIND_SLANT, 0, z], index * 6 + 3);
    }
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(positions, 3));
    return { geometry, floors };
  }, [bounds]);

  const count = Math.round(MAX_DROPS * level);
  useEffect(() => drops.geometry.setDrawRange(0, count * 2), [drops, count]);
  useEffect(() => () => drops.geometry.dispose(), [drops]);

  useFrame((_, delta) => {
    if (!count || !lines.current) return;
    const attribute = lines.current.geometry.attributes.position;
    const values = attribute.array;
    // Un cuadro lento (pestaña oculta) no debe teletransportar las gotas.
    const fall = reduceMotion ? 0 : FALL_SPEED_M_S * Math.min(delta, 0.1);
    for (let index = 0; index < count; index += 1) {
      const top = index * 6;
      let y = values[top + 1] - fall;
      if (y < drops.floors[index]) y += FALL_FROM_M;
      values[top + 1] = y;
      values[top + 4] = y - DROP_LENGTH_M;
    }
    attribute.needsUpdate = true;
  });

  if (!count) return null;
  return (
    <lineSegments ref={lines} geometry={drops.geometry} frustumCulled={false}>
      <lineBasicMaterial color={color} transparent opacity={0.55} depthWrite={false} />
    </lineSegments>
  );
}
