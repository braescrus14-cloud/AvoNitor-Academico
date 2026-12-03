/**
 * El bloque de tierra: bandeja, tierra con sus capas y piedras vistas por el vidrio, el
 * marco de aluminio (ángulos en las esquinas y pletinas arriba), el aguacate, las dos
 * sondas capacitivas y la estaca con el gotero de botón.
 */
import { avocado, leavesOf, seeded } from '../../comun/avocado.mjs';
import { k } from '../../comun/kit.mjs';
import { Dots, Ln, d, at, frameZ, post, slab, turned } from '../draw.mjs';
import { DRIPPER_Z, FRAME_TOP, P, PROBES, SOIL, SOIL_TOP, STAKE, STRATA, TRAY_H, TREE } from '../scene.mjs';

/** Puntos que usan los cables y la figura viva (sondas, gotero, tierra mojada). */
export const SOIL_LIVE = {};

/** Ángulo de aluminio: alas de `FLANGE` y espesor `SHEET`, pegadas por fuera a la tierra. */
const FLANGE = 5;
const SHEET = 0.8;
const RIM_H = 6;

const [x0, y0, x1, y1] = [SOIL.x, SOIL.y, SOIL.x + SOIL.w, SOIL.y + SOIL.d];

/** Piedras y raicillas vistas por el vidrio: puntos fijos en las dos caras que se ven. */
function pebbles() {
  const random = seeded(11);
  const points = [];
  for (let i = 0; i < 70; i += 1) {
    const z = TRAY_H + 2 + random() * (STRATA[1] - TRAY_H - 4);
    const along = random();
    points.push(i % 2 ? [x0 + FLANGE + 1 + along * (SOIL.w - 2 * FLANGE - 2), y1, z] : [x1, y0 + FLANGE + 1 + along * (SOIL.d - 2 * FLANGE - 2), z]);
  }
  return Dots(points.map(at), { size: 0.55, tone: 'lo' });
}

function block() {
  const tray = { x: x0 - 2, y: y0 - 2, w: SOIL.w + 4, d: SOIL.d + 4, r: 1.6 };
  slab('soil.tray', tray, 0, TRAY_H, { tone: 'lo' }, { steps: 3, bevel: 0.6 });
  const random = seeded(5);
  const grains = Array.from({ length: 60 }, () => at([x0 + 3 + random() * (SOIL.w - 6), y0 + 3 + random() * (SOIL.d - 6), SOIL_TOP]));
  slab('soil.earth', SOIL, TRAY_H, SOIL_TOP - TRAY_H, { tone: 'lo' }, {
    steps: 2,
    bevel: 0,
    inner: STRATA.map((z, i) => Ln(k.sideSeam(SOIL, z, P, 2), { tone: i === 2 ? 'faint' : 'lo' })).join('') + pebbles(),
    extra: Dots(grains, { size: 0.4, tone: 'lo' }),
  });
}

/** Ángulos de las esquinas y pletinas de arriba: el marco que sostiene los vidrios. */
function frame() {
  const corners = [
    [x0, y0, -1, -1],
    [x1, y0, 1, -1],
    [x0, y1, -1, 1],
    [x1, y1, 1, 1],
  ];
  const height = FRAME_TOP - TRAY_H;
  for (const [cx, cy, sx, sy] of corners) {
    const alongX = { x: sx < 0 ? cx - SHEET : cx - FLANGE, y: sy < 0 ? cy - SHEET : cy, w: FLANGE + SHEET, d: SHEET, r: 0.2 };
    const alongY = { x: sx < 0 ? cx - SHEET : cx, y: sy < 0 ? cy : cy - FLANGE, w: SHEET, d: FLANGE, r: 0.2 };
    slab('frame.angle', alongX, TRAY_H, height, { tone: 'mid' }, { steps: 2, bevel: 0 });
    slab('frame.angle', alongY, TRAY_H, height, { tone: 'mid' }, { steps: 2, bevel: 0 });
  }
  const bars = [
    { x: x0 + FLANGE, y: y0 - SHEET, w: SOIL.w - 2 * FLANGE, d: SHEET, r: 0.2 },
    { x: x0 + FLANGE, y: y1, w: SOIL.w - 2 * FLANGE, d: SHEET, r: 0.2 },
    { x: x0 - SHEET, y: y0 + FLANGE, w: SHEET, d: SOIL.d - 2 * FLANGE, r: 0.2 },
    { x: x1, y: y0 + FLANGE, w: SHEET, d: SOIL.d - 2 * FLANGE, r: 0.2 },
  ];
  for (const bar of bars) {
    const screws = bar.w > bar.d ? [[bar.x + 3, bar.y + bar.d / 2], [bar.x + bar.w - 3, bar.y + bar.d / 2]] : [[bar.x + bar.w / 2, bar.y + 3], [bar.x + bar.w / 2, bar.y + bar.d - 3]];
    slab('frame.bar', bar, FRAME_TOP - RIM_H, RIM_H, { tone: 'mid' }, { steps: 2, bevel: 0, extra: Dots(screws.map(([x, y]) => at([x, y, FRAME_TOP])), { size: 0.4 }) });
  }
}

/** Sonda capacitiva: la hoja va enterrada; se ve la cabeza con su electrónica y el conector. */
function probe({ x, y }, index) {
  const head = { x: x - 3.6, y: y - 0.8, w: 7.2, d: 1.6, r: 0.3 };
  const chip = { x: x - 2, y: y + 0.8, w: 4, d: 0.7, r: 0.15 };
  const plug = { x: x - 1.8, y: y - 1.2, w: 3.6, d: 2.4, r: 0.3 };
  slab(`probe.${index}.head`, head, SOIL_TOP, 9, { tone: 'hi' }, { steps: 2, bevel: 0.2, inner: Ln(k.sideSeam(head, SOIL_TOP + 3, P, 2), { tone: 'lo' }), attrs: ' data-station="0"' });
  slab(`probe.${index}.chip`, chip, SOIL_TOP + 4, 3, { tone: 'mid' }, { steps: 2, bevel: 0 });
  slab(`probe.${index}.plug`, plug, SOIL_TOP + 9, 2.6, { tone: 'lo' }, { steps: 2, bevel: 0.2 });
  return [x, y, SOIL_TOP + 11.6];
}

/** Estaca con el gotero de botón: el tubo de goteo llega por arriba y la gota cae del pico. */
function dripper() {
  post('stake.spike', [STAKE.x, STAKE.y], 0.7, SOIL_TOP, DRIPPER_Z - SOIL_TOP - 2.4, { tone: 'lo' }, { steps: 12 });
  const F = frameZ([STAKE.x, STAKE.y, DRIPPER_Z - 2.4]);
  turned('stake.dripper', F, [[0, 1.2], [0.8, 3, 1], [2.4, 3.2, 1], [3.6, 2.4, 1], [4.4, 1.1]], { tone: 'hi' }, { steps: 40, attrs: ' data-station="2"' });
  turned('stake.barb', frameZ([STAKE.x, STAKE.y, DRIPPER_Z + 2]), [[0, 1.2], [1.6, 1.5], [2.6, 1.4]], { tone: 'mid' }, { steps: 18 });
  SOIL_LIVE.inlet = [STAKE.x, STAKE.y, DRIPPER_Z + 4.6];
  SOIL_LIVE.wet = k.onTop(k.circleRing(STAKE.x, STAKE.y, 7, 40), SOIL_TOP, P, true);
}

/** Dibuja el bloque, el marco, el aguacate, las sondas y el gotero. */
export function soil() {
  block();
  frame();
  avocado(d, P, [...TREE, SOIL_TOP], { leaves: leavesOf({ count: 16, first: 22, rise: 3.2, longest: 25, taper: 1.3 }), leafWidth: 5.2, stemR: 1.6 });
  SOIL_LIVE.probes = PROBES.map(probe);
  dripper();
}
