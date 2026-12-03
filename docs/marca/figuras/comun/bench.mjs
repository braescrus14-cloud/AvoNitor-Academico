/**
 * El banco de las figuras: placa sobre cuatro patas, ranura perimetral, tornillos de
 * esquina, una regla con marcas y la placa de identificación. Se pinta primero y es el
 * suelo de todo lo demás (`stand.plate`).
 */
import { A, k } from './kit.mjs';

/**
 * @param {ReturnType<typeof import('./drawing.mjs').drawing>} d Ayudantes de la figura.
 * @param {object} P Proyección de la figura.
 * @param {{
 *   plate: { x: number, y: number, w: number, d: number, r: number },
 *   thickness: number,
 *   foot: number,
 *   ruler: { x: number, y: number, w: number, d: number, r: number },
 *   label: { x: number, y: number, w: number, d: number, r: number },
 * }} layout
 * @returns {string} SVG del banco, que va debajo de todos los ítems ordenados.
 */
export function bench(d, P, { plate, thickness, foot, ruler, label }) {
  const { Dots, Ln, S, at } = d;
  const byDepth = (points) => [...points].sort((a, b) => k.depthOf([a[0], a[1], 0], P) - k.depthOf([b[0], b[1], 0], P));
  const out = [`<path class="iso-halo" d="${k.haloOf(plate, -thickness - foot, thickness, P)}"/>`];
  for (const [x, y] of byDepth(k.corners(plate, 22))) {
    out.push(S(k.cylinder(x, y, 7, -thickness - foot, 1.6, P, 28), { tone: 'lo' }));
    out.push(S(k.cylinder(x, y, 5.4, -thickness - foot + 1.6, foot - 1.6, P, 28), { tone: 'mid' }));
  }
  out.push(S(k.slabOf(plate, -thickness, thickness, P, 8, 1.6), { tone: 'mid', inner: Ln(k.sideSeam(plate, -4, P, 8), { tone: 'faint' }) }));
  out.push(Ln(k.planOutline(k.insetPlan(plate, 5), 0, P), { tone: 'lo' }));
  const screws = k.corners(plate, 10);
  out.push(Ln(screws.map(([x, y]) => k.ring(x, y, 2.2, 0, P, 16)).join(''), { tone: 'lo' }));
  out.push(Dots(screws.map(([x, y]) => at([x, y, 0])), { size: 0.5 }));
  d.R.solid(A.slab(plate, -thickness, thickness, { name: 'stand.plate', ground: true }, 8));

  out.push(S(k.slabOf(ruler, 0, 0.6, P, 3), { tone: 'lo', crease: 'none' }));
  const ticks = k.topTicks(ruler.x + 4, ruler.x + ruler.w - 4, 4, 5, ruler.y, 0.6, [1.8, 3.4], P);
  out.push(Ln(ticks.minor, { tone: 'lo' }), Ln(ticks.major, { tone: 'mid' }));
  out.push(Dots([at([ruler.x + 2, ruler.y + 3, 0.6]), at([ruler.x + ruler.w - 2, ruler.y + 3, 0.6])], { size: 0.45 }));

  out.push(S(k.slabOf(label, 0, 0.8, P, 3), { tone: 'lo', crease: 'none' }));
  out.push(Ln(k.planOutline(k.insetPlan(label, 1.4), 0.8, P, 3), { tone: 'faint' }));
  out.push(Ln([26, 18, 22].map((w, i) => k.lineOnTop([label.x + 4, label.y + 3.4 + i * 3], [label.x + 4 + w, label.y + 3.4 + i * 3], 0.8, P)).join(''), { tone: 'lo', free: true }));
  out.push(Dots([at([label.x + label.w - 2.6, label.y + 2.4, 0.8]), at([label.x + label.w - 2.6, label.y + label.d - 2.4, 0.8])], { size: 0.45 }));
  return out.join('');
}
