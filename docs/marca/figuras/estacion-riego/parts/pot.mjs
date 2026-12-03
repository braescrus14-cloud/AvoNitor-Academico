/**
 * La maceta con el aguacate joven: plato, cuerpo cónico, borde, tierra, el árbol, la
 * estaca del gotero (el gotero arriba, la boquilla de donde cae la gota) y la sonda
 * capacitiva de humedad clavada en la tierra.
 */
import { avocado, seeded } from '../../comun/avocado.mjs';
import { A, G, k } from '../../comun/kit.mjs';
import * as drawingOf from '../draw.mjs';
import { Dots, Ln, R, S, at, disc, frameZ, post, put, slab, turned } from '../draw.mjs';
import { DRIPPER_Z, P, POT, PROBE, SOIL_Z, STAKE } from '../scene.mjs';

/** Puntos de la maceta que usa la figura viva (gota, mancha húmeda) y los cables. */
export const POT_LIVE = {};

const BODY_BOTTOM = 2;
const BODY_TOP = SOIL_Z - 0.4;
const RIM = { inner: 22.4, outer: 25.2, top: 30 };
const SOIL_R = 22.3;

function pot() {
  post('pot.saucer', [POT.x, POT.y], 22, 0, BODY_BOTTOM, { tone: 'lo' }, { steps: 72, bevel: 0.6 });
  const F = frameZ([POT.x, POT.y, BODY_BOTTOM]);
  turned('pot.body', F, [[0, 19], [BODY_TOP - BODY_BOTTOM, 23.2]], { tone: 'mid' }, { steps: 80, inner: Ln(k.sideArc(POT.x, POT.y, 20.4, 9, P, 40), { tone: 'faint' }) });
  const random = seeded(7);
  const grains = [];
  while (grains.length < 46) {
    const [dx, dy] = [(random() * 2 - 1) * 20, (random() * 2 - 1) * 20];
    if (Math.hypot(dx, dy) < 19.5) grains.push(at([POT.x + dx, POT.y + dy, SOIL_Z]));
  }
  post('pot.soil', [POT.x, POT.y], SOIL_R, BODY_TOP, SOIL_Z - BODY_TOP, { tone: 'lo' }, { steps: 72, extra: `<path class="station-wet" data-part="wet" d="${k.onTop(k.circleRing(STAKE.x + 4.4, STAKE.y, 6.2, 40), SOIL_Z, P, true)}"/>` + Dots(grains, { size: 0.42, tone: 'lo' }) });
  const RF = frameZ([POT.x, POT.y, 0]);
  const shape = R.solid(A.ring(RF, BODY_TOP, RIM.top, RIM.inner, RIM.outer, { name: 'pot.rim' }));
  put('pot.rim', [POT.x, POT.y, RIM.top], S(G.ringBand(BODY_TOP, RIM.top, RIM.inner, RIM.outer, RF, P), { tone: 'mid' }), [shape]);
}

function tree() {
  avocado(drawingOf, P, [POT.x + 4, POT.y - 4, SOIL_Z]);
}

function dripper() {
  post('stake.spike', [STAKE.x, STAKE.y], 0.7, SOIL_Z, DRIPPER_Z - SOIL_Z, { tone: 'lo' }, { steps: 12 });
  const F = frameZ([STAKE.x, STAKE.y, DRIPPER_Z]);
  turned('stake.dripper', F, [[0, 1.1], [1, 2.4, 1], [3.2, 2.7, 1], [5.4, 2.3, 1], [6.2, 1.2]], { tone: 'hi' }, { steps: 40 });
  const inlet = G.frameOf([STAKE.x, STAKE.y, DRIPPER_Z + 4], [-1, 0, 0], [0, 1, 0], [0, 0, 1]);
  disc('stake.barb', inlet, 2.3, 5, 1.4, { tone: 'mid' }, { steps: 20 });
  const outlet = G.frameOf([STAKE.x, STAKE.y, DRIPPER_Z + 1.6], [1, 0, 0], [0, 1, 0], [0, 0, 1]);
  disc('stake.nozzle', outlet, 2.3, 4.4, 0.6, { tone: 'mid' }, { steps: 12 });
  POT_LIVE.inlet = [STAKE.x - 5, STAKE.y, DRIPPER_Z + 4];
  POT_LIVE.drop = { from: [STAKE.x + 4.4, STAKE.y, DRIPPER_Z + 1.2], to: [STAKE.x + 4.4, STAKE.y, SOIL_Z] };
}

function probe() {
  const blade = { x: PROBE.x - 0.8, y: PROBE.y - 3.6, w: 1.6, d: 7.2, r: 0.3 };
  slab('probe.blade', blade, SOIL_Z, 38 - SOIL_Z, { tone: 'mid' }, { steps: 2, bevel: 0, extra: Ln(k.segment([blade.x + blade.w, blade.y, 32], [blade.x + blade.w, blade.y + blade.d, 32], P), { tone: 'lo' }) });
  slab('probe.head', { x: PROBE.x - 1.2, y: PROBE.y - 4, w: 2.4, d: 8, r: 0.4 }, 38, 8, { tone: 'hi' }, { steps: 2, bevel: 0.3 });
  // El conector sale por el costado: el cable baja hacia el banco sin dar la vuelta en el aire.
  const plug = { x: PROBE.x - 1.2 - 2.4, y: PROBE.y - 2.4, w: 2.4, d: 4.8, r: 0.3 };
  slab('probe.plug', plug, 41, 3, { tone: 'lo' }, { steps: 2, bevel: 0 });
  POT_LIVE.probe = [plug.x, PROBE.y, 42.5];
}

/** Dibuja la maceta, el árbol, el gotero y la sonda. */
export function potAndTree() {
  pot();
  tree();
  dripper();
  probe();
}
