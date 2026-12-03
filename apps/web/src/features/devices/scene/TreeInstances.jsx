import { useLayoutEffect, useMemo, useRef } from 'react';
import { Color, ConeGeometry, CylinderGeometry, IcosahedronGeometry, Object3D } from 'three';

/** Medidas de ejemplo de un aguacate adulto: copa ancha y redonda de ~4 m. */
const SHAPES = {
  round: {
    trunkHeight: 1.6,
    canopy: () => new IcosahedronGeometry(1.9, 0),
    canopyY: 2.6,
    squash: 0.82,
  },
  cone: { trunkHeight: 1.2, canopy: () => new ConeGeometry(1.8, 6.5, 6), canopyY: 4.2, squash: 1 },
};

const dummy = new Object3D();
const tint = new Color();

/**
 * Árboles dibujados con instancias (una sola llamada de dibujo para cientos de árboles):
 * tronco y copa redonda para el aguacate, cónica para el bosque de alrededor.
 *
 * @param {{
 *   items: { x: number, y: number, z: number, scale: number, shade: number }[],
 *   shape: 'round' | 'cone',
 *   colors: [Color, Color],
 *   trunkColor: Color,
 *   castShadow?: boolean,
 *   dryTint?: { color: Color, levels: number[] },
 * }} props `colors`: la copa va de un color al otro según `shade` de cada árbol. `dryTint`
 *   palidece la copa de cada árbol según lo seco del suelo bajo él (`levels`, 0–1).
 */
export function TreeInstances({ items, shape, colors, trunkColor, castShadow = false, dryTint }) {
  const config = SHAPES[shape];
  const trunks = useRef(null);
  const canopies = useRef(null);
  const geometries = useMemo(
    () => ({
      trunk: new CylinderGeometry(0.16, 0.26, config.trunkHeight, 5),
      canopy: config.canopy(),
    }),
    [config],
  );

  useLayoutEffect(() => {
    items.forEach((item, index) => {
      dummy.position.set(item.x, item.y + (config.trunkHeight * item.scale) / 2, item.z);
      dummy.scale.setScalar(item.scale);
      dummy.rotation.set(0, item.shade * Math.PI * 2, 0);
      dummy.updateMatrix();
      trunks.current.setMatrixAt(index, dummy.matrix);

      dummy.position.y = item.y + config.canopyY * item.scale;
      dummy.scale.set(item.scale, item.scale * config.squash, item.scale);
      dummy.updateMatrix();
      canopies.current.setMatrixAt(index, dummy.matrix);
      tint.copy(colors[0]).lerp(colors[1], item.shade);
      // Un aguacate con estrés hídrico pierde brillo y amarillea, no se seca del todo.
      if (dryTint) tint.lerp(dryTint.color, dryTint.levels[index] * 0.6);
      canopies.current.setColorAt(index, tint);
    });
    trunks.current.instanceMatrix.needsUpdate = true;
    canopies.current.instanceMatrix.needsUpdate = true;
    if (canopies.current.instanceColor) canopies.current.instanceColor.needsUpdate = true;
  }, [items, colors, config, dryTint]);

  return (
    <group>
      <instancedMesh
        ref={trunks}
        args={[geometries.trunk, undefined, items.length]}
        castShadow={castShadow}
      >
        <meshStandardMaterial color={trunkColor} roughness={1} flatShading />
      </instancedMesh>
      <instancedMesh
        ref={canopies}
        args={[geometries.canopy, undefined, items.length]}
        castShadow={castShadow}
        receiveShadow
      >
        <meshStandardMaterial roughness={0.9} flatShading />
      </instancedMesh>
    </group>
  );
}
