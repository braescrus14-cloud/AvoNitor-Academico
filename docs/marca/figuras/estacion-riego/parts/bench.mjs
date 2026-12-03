/**
 * El banco de la estación: el de `comun/bench.mjs`, con la regla en el borde delantero y la
 * placa de identificación a la derecha.
 */
import { bench as benchOf } from '../../comun/bench.mjs';
import * as d from '../draw.mjs';
import { FOOT_H, P, PLATE, PLATE_H } from '../scene.mjs';

/** Devuelve el SVG del banco, que va debajo de todos los ítems ordenados. */
export function bench() {
  return benchOf(d, P, {
    plate: PLATE,
    thickness: PLATE_H,
    foot: FOOT_H,
    ruler: { x: PLATE.x + 16, y: PLATE.y + PLATE.d - 9, w: 150, d: 6, r: 1 },
    label: { x: PLATE.x + PLATE.w - 62, y: PLATE.y + PLATE.d - 19, w: 40, d: 13, r: 1.2 },
  });
}
