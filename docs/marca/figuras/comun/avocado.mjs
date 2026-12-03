/**
 * Aguacate joven: tallo con su cuello y su yema, y hojas lanceoladas que suben en espiral
 * (cada una girada el ángulo de oro respecto a la anterior), cada una un sólido delgado con
 * su nervadura central. Lo usan las figuras de la estación de riego y de «Cómo funciona».
 */
import { A, G, k } from './kit.mjs';

/** Giro entre hojas sucesivas, en radianes: el ángulo de oro deja ver todas las hojas. */
const LEAF_TURN = 2.4;
const LEAF_THICKNESS = 0.5;

/**
 * Hojas de un aguacate de `count` hojas: altura sobre la tierra, giro, largo e inclinación.
 * Las del medio son las más largas y las de arriba se paran más.
 */
export function leavesOf({ count = 14, first = 22, rise = 3.4, longest = 24, taper = 1.5, tilt = 0.5, lift = 0.05 } = {}) {
  const peak = Math.floor((count - 1) / 2);
  return Array.from({ length: count }, (_, i) => ({
    height: first + i * rise,
    turn: i * LEAF_TURN,
    length: longest - Math.abs(i - peak) * taper,
    tilt: tilt - i * lift,
  }));
}

/** Contorno convexo de una hoja: punta aguda y base que nace del tallo. */
function leafOutline(length, width, stemR) {
  const half = (t) => Math.sin(Math.PI * t) ** 0.85 * width * (1 - 0.25 * t);
  return Array.from({ length: 15 }, (_, i) => [stemR + (i / 14) * length, half(i / 14)]).concat(
    Array.from({ length: 13 }, (_, i) => {
      const t = 1 - (i + 1) / 14;
      return [stemR + t * length, -half(t)];
    }),
  );
}

/**
 * Dibuja el árbol plantado en `[x, y, soilZ]`.
 *
 * @param {ReturnType<typeof import('./drawing.mjs').drawing>} d Ayudantes de la figura.
 * @param {object} P Proyección de la figura.
 * @param {{ leaves?: ReturnType<typeof leavesOf>, leafWidth?: number, stemR?: number }} [options]
 * @returns {number} Altura de la yema (z del tope del tallo).
 */
export function avocado(d, P, [x, y, soilZ], { leaves = leavesOf(), leafWidth = 4.6, stemR = 1.4 } = {}) {
  const top = soilZ + leaves[leaves.length - 1].height + 3;
  d.post('tree.flare', [x, y], stemR + 0.8, soilZ, 1.4, { tone: 'lo' }, { steps: 20 });
  d.post('tree.stem', [x, y], stemR, soilZ + 1.4, top - soilZ - 1.4, { tone: 'mid' }, { steps: 14, inner: d.Ln(k.sideArc(x, y, stemR, soilZ + 9, P, 10), { tone: 'faint' }) });
  d.post('tree.bud', [x, y], stemR / 2, top, 2.2, { tone: 'hi' }, { steps: 10 });
  for (const { height, turn, length, tilt } of leaves) {
    const along = [Math.cos(turn) * Math.cos(tilt), Math.sin(turn) * Math.cos(tilt), Math.sin(tilt)];
    const across = [-Math.sin(turn), Math.cos(turn), 0];
    const normal = G.unit3(G.cross3(along, across));
    const F = G.frameOf([x, y, soilZ + height], normal, along, across);
    const outline = leafOutline(length, leafWidth, stemR);
    // La nervadura va en la cara que se ve, de la base de la hoja a la punta.
    const face = G.dot3(normal, d.V) > 0 ? LEAF_THICKNESS : 0;
    const lifted = G.add3(F.o, G.mul3(F.a, face));
    const rib = k.pathOf([G.add3(lifted, G.mul3(along, stemR)), G.add3(lifted, G.mul3(along, stemR + length))].map(d.at));
    const shape = d.R.solid(A.prism(F, outline, 0, LEAF_THICKNESS, { name: 'tree.leaf', owner: 'tree' }));
    d.put('tree.leaf', G.add3(F.o, G.mul3(along, stemR + length / 2)), d.S(G.prismOf(F, outline, 0, LEAF_THICKNESS, P), { tone: 'mid' }) + d.Ln(rib, { tone: 'lo' }), [shape]);
  }
  return top;
}

/** Pseudoaleatorio fijo: la tierra y las piedras salen igual en cada compilación. */
export function seeded(seed) {
  let value = seed;
  return () => {
    value = (value * 16807) % 2147483647;
    return value / 2147483647;
  };
}
