/**
 * La electroválvula de riego: cámara sobre su pie, bonete atornillado, control de caudal en
 * T y el solenoide (lo que el relé del nodo enciende). Por la derecha llega el agua: el tubo
 * sale del banco, dobla en un codo, pasa por la llave de paso y la unión. Por la izquierda,
 * el reductor al tubo de goteo que sube al bloque de tierra.
 */
import { A, G, k } from '../../comun/kit.mjs';
import { Dots, Ln, R, S, at, ball, disc, frameZ, post, put, slab, turned } from '../draw.mjs';
import { P, RISER, VALVE, VALVE_Z } from '../scene.mjs';

/** Puntos de la válvula que usan los cables, la ruta del dato y la figura viva. */
export const VALVE_LIVE = {};

const HEX = 6;
const CHAMBER_R = 8.4;
const CHAMBER_TOP = 13;
const BONNET_TOP = 15.8;
const PAD_R = 4;
const PAD_TO = CHAMBER_R + 2;
const PIPE_R = 2.4;
const ELBOW_R = 2.8;
/** El codo y sus dos tubos son una sola pieza: los tubos entran al codo. */
const INLET = 'water.inlet';
const [VX, VY] = [VALVE.x, VALVE.y];
const along = (sign, x = VX) => G.frameOf([x, VY, VALVE_Z], [sign, 0, 0], [0, 1, 0], [0, 0, 1]);
/** Hilos de rosca: arcos visibles alrededor de un niple. */
const threads = (F, from, to, r, count) =>
  Array.from({ length: count }, (_, i) => G.arcOf(F, from + ((i + 0.5) * (to - from)) / count, r, P)).join('');

function body() {
  post('valve.foot', [VX, VY], CHAMBER_R + 0.8, 0, 1.4, { tone: 'lo' }, { steps: 56, bevel: 0.3 });
  const chamber = post('valve.chamber', [VX, VY], CHAMBER_R, 1.4, CHAMBER_TOP - 1.4, { tone: 'mid' }, { steps: 64, inner: Ln(k.sideArc(VX, VY, CHAMBER_R, 4, P, 32), { tone: 'faint' }) });
  for (const sign of [-1, 1]) {
    const F = along(sign);
    const shape = R.solid(A.disc(F, Math.sqrt(CHAMBER_R ** 2 - PAD_R ** 2) - 0.2, PAD_TO, PAD_R, { name: 'valve.pad', cut: chamber.shapes[0], seated: true }));
    put('valve.pad', [VX + sign * (CHAMBER_R + 1), VY, VALVE_Z], S(G.saddleOf(F, PAD_R, CHAMBER_R, PAD_TO, P), { tone: 'mid' }), [shape]);
    disc('valve.port', F, PAD_TO, PAD_TO + 2.6, 4.4, { tone: 'mid' }, { steps: HEX });
    disc('valve.nipple', F, PAD_TO + 2.6, PAD_TO + 5.6, 3.2, { tone: 'mid' }, { steps: 28, extra: Ln(threads(F, PAD_TO + 2.6, PAD_TO + 5.6, 3.2, 4), { tone: 'lo' }) });
  }
  const screws = Array.from({ length: 6 }, (_, i) => {
    const angle = (i / 6) * Math.PI * 2 + 0.25;
    return at([VX + Math.cos(angle) * 7.6, VY + Math.sin(angle) * 7.6, BONNET_TOP]);
  });
  post('valve.bonnet', [VX, VY], CHAMBER_R + 0.8, CHAMBER_TOP, BONNET_TOP - CHAMBER_TOP, { tone: 'mid' }, { steps: 64, bevel: 0.4, extra: Dots(screws, { size: 0.45, tone: 'hi' }) });
}

/** Control de caudal: vástago con su manija en T. */
function flowControl() {
  const [x, y] = [VX - 3.6, VY - 3.4];
  post('valve.stem', [x, y], 1.3, BONNET_TOP, 3.8, { tone: 'mid' }, { steps: 16 });
  slab('valve.handle', { x: x - 1, y: y - 4.5, w: 2, d: 9, r: 0.6 }, BONNET_TOP + 3.8, 1.6, { tone: 'lo' }, { steps: 3, bevel: 0.3 });
}

/** Solenoide: tuerca, bobina, tapa y la funda por donde sale el cable del nodo. */
function solenoid() {
  const [x, y] = [VX + 3.4, VY + 3];
  post('solenoid.nut', [x, y], 3.6, BONNET_TOP, 1.6, { tone: 'lo' }, { steps: HEX });
  post('solenoid.coil', [x, y], 3.2, BONNET_TOP + 1.6, 9.6, { tone: 'hi' }, { steps: 40, inner: Ln(k.sideArc(x, y, 3.2, BONNET_TOP + 8, P, 20), { tone: 'faint' }), attrs: ' data-station="2"' });
  post('solenoid.cap', [x, y], 3.5, BONNET_TOP + 11.2, 1.2, { tone: 'lo' }, { steps: 40, bevel: 0.3 });
  const top = BONNET_TOP + 12.4;
  turned('solenoid.boot', frameZ([x, y, top]), [[0, 1.7], [1.2, 1.4, 1], [2.6, 1]], { tone: 'mid' }, { steps: 20 });
  VALVE_LIVE.lead = [x, y, top + 2.6];
}

/** Entrada: unión, llave de paso, tubo y codo sobre el tubo que sube del banco. */
function inlet() {
  const F = along(1);
  const start = PAD_TO + 5.6;
  disc('inlet.union', F, start, start + 3, 4.4, { tone: 'mid' }, { steps: HEX });
  const tap = VX + start + 3 + 8;
  const T = along(1, tap);
  disc('tap.hex.in', T, -5, -3, 3.8, { tone: 'mid' }, { steps: HEX });
  turned('tap.body', T, [[-3, 3], [-2, 3.8, 1], [2, 3.8, 1], [3, 3]], { tone: 'mid' }, { steps: 40 });
  disc('tap.hex.out', T, 3, 5, 3.8, { tone: 'mid' }, { steps: HEX });
  post('tap.stem', [tap, VY], 1, VALVE_Z + 3.7, 2.2, { tone: 'mid' }, { steps: 12 });
  slab('tap.lever', { x: tap - 1.2, y: VY - 1.2, w: 11, d: 2.4, r: 0.8 }, VALVE_Z + 5.9, 1.4, { tone: 'lo' }, { steps: 3, bevel: 0.3 });
  const elbow = [RISER.x, RISER.y, VALVE_Z];
  ball('inlet.elbow', elbow, ELBOW_R, { tone: 'mid' }, { owner: INLET });
  const seat = Math.sqrt(ELBOW_R ** 2 - PIPE_R ** 2);
  disc('inlet.pipe', along(1, 0), VX + start + 3, tap - 5, PIPE_R, { tone: 'mid' }, { steps: 28, owner: INLET });
  disc('inlet.pipe', along(1, 0), tap + 5, RISER.x - seat, PIPE_R, { tone: 'mid' }, { steps: 28, owner: INLET });
  post('riser.pipe', [RISER.x, RISER.y], PIPE_R, 1.6, VALVE_Z - seat - 1.6, { tone: 'mid' }, { steps: 28, owner: INLET });
  const screws = [0, 1, 2, 3].map((i) => at([RISER.x + Math.cos(i * 1.57 + 0.78) * 3.6, RISER.y + Math.sin(i * 1.57 + 0.78) * 3.6, 1.6]));
  post('riser.flange', [RISER.x, RISER.y], 4.8, 0, 1.6, { tone: 'lo' }, { steps: 36, bevel: 0.3, extra: Dots(screws, { size: 0.45 }) });
}

/** Salida: reductor y espiga del tubo de goteo. */
function outlet() {
  const F = along(-1);
  const start = PAD_TO + 5.6;
  turned('outlet.reducer', F, [[start, 3.4], [start + 2, 3.4], [start + 5, 1.8]], { tone: 'mid' }, { steps: 28 });
  turned('outlet.barb', F, [[start + 5, 1.6], [start + 6.4, 1.6], [start + 7.4, 1.3]], { tone: 'mid' }, { steps: 20 });
  VALVE_LIVE.drip = [VX - start - 7.4, VY, VALVE_Z];
}

/** Dibuja la válvula con su entrada y su salida. */
export function valve() {
  body();
  flowControl();
  solenoid();
  inlet();
  outlet();
  VALVE_LIVE.anchor = [VX + 3.4, VY + 3, BONNET_TOP + 8];
}
