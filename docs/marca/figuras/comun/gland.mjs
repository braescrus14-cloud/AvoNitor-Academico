/**
 * Prensaestopas en la pared de una caja: tuerca por dentro, cuerpo hexagonal y domo por
 * donde sale el cable.
 */
import { G } from './kit.mjs';

/**
 * @param {ReturnType<typeof import('./drawing.mjs').drawing>} d Ayudantes de la figura.
 * @param {string} name Nombre base de las piezas.
 * @param {{ o: number[], a: number[] }} F Marco en la cara exterior de la pared, con el eje hacia afuera.
 * @param {number} wall Espesor de la pared.
 * @param {{ locknut?: boolean }} [options] En una caja cerrada la tuerca de adentro no se ve
 *   y no se dibuja.
 * @returns {{ outside: number[], inside: number[] }} Donde empieza el cable afuera y adentro.
 */
export function gland(d, name, F, wall, { locknut = true } = {}) {
  if (locknut) d.disc(`${name}.locknut`, G.frameOf(G.add3(F.o, G.mul3(F.a, -wall)), F.a, F.u, F.v), -1.6, 0, 3.4, { tone: 'lo' }, { steps: 6 });
  d.disc(`${name}.body`, F, 0, 3.2, 3.6, { tone: 'mid' }, { steps: 6 });
  d.turned(`${name}.dome`, F, [[3.2, 2.9], [4.4, 2.7, 1], [5.4, 2.1, 1], [6, 1.5]], { tone: 'mid' }, { steps: 32 });
  return { outside: G.add3(F.o, G.mul3(F.a, 6)), inside: G.add3(F.o, G.mul3(F.a, -wall - 1.6)) };
}
