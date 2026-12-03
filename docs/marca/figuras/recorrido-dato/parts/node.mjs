/**
 * El nodo en su mástil: la caja estanca en su pletina (tapa con tornillos, placa de datos,
 * LED de estado y el sensor de luz BH1750 bajo una cúpula), los prensaestopas del costado
 * por donde salen los cables de las sondas y de la electroválvula, la antena Wi-Fi y el abrigo
 * de radiación del DHT22 colgado de un brazo.
 */
import { gland } from '../../comun/gland.mjs';
import { G, k } from '../../comun/kit.mjs';
import { Dots, Ln, at, d, frameZ, path3, post, slab, turned } from '../draw.mjs';
import { BRACKET_T, ENCLOSURE, ENCLOSURE_H, ENCLOSURE_Z, MAST, MAST_TOP, P, SHIELD, SHIELD_PITCH, SHIELD_PLATES, SHIELD_Z, SOIL_TOP } from '../scene.mjs';

/** Puntos del nodo que usan los cables, la ruta del dato y la figura viva. */
export const NODE = {};

const BOX = { ...ENCLOSURE };
const TOP = ENCLOSURE_Z + ENCLOSURE_H;
const FRONT = BOX.x + BOX.w;
const CX = BOX.x + BOX.w / 2;
/** Y de los prensaestopas de abajo: sonda del fondo, sonda del frente y electroválvula. */
/**
 * Prensaestopas de la cara +y, de abajo hacia arriba: sonda del fondo, sonda del frente y
 * electroválvula. Cada cable sale hasta su carril (`lane`, más afuera cuanto más alto) y
 * baja; así las tres «U» quedan anidadas y no se cruzan.
 */
const SIDE_GLANDS = [
  { name: 'probe0', z: ENCLOSURE_Z + 6, lane: 9 },
  { name: 'probe1', z: ENCLOSURE_Z + 14, lane: 12 },
  { name: 'valve', z: ENCLOSURE_Z + 22, lane: 15 },
];
const ANTENNA = { y: BOX.y + 3.6, length: 30 };
const LIGHT_Y = BOX.y + BOX.d - 4.4;
/** La caja está cerrada: las tuercas de los prensaestopas quedan por dentro. */
const CLOSED = { locknut: false };

function mast() {
  slab('mast.post', MAST, SOIL_TOP, MAST_TOP - SOIL_TOP, { tone: 'mid' }, { steps: 2, bevel: 0.3 });
  const cap = { x: MAST.x - 0.6, y: MAST.y - 0.6, w: MAST.w + 1.2, d: MAST.d + 1.2, r: 0.8 };
  slab('mast.cap', cap, MAST_TOP, 1.6, { tone: 'lo' }, { steps: 3, bevel: 0.4 });
  const bracket = { x: MAST.x + MAST.w, y: BOX.y - 2, w: BRACKET_T, d: BOX.d + 4, r: 0.3 };
  const screws = [
    [bracket.y + 1, ENCLOSURE_Z - 2],
    [bracket.y + bracket.d - 1, ENCLOSURE_Z - 2],
    [bracket.y + 1, TOP + 2],
    [bracket.y + bracket.d - 1, TOP + 2],
  ].map(([y, z]) => at([bracket.x + BRACKET_T, y, z]));
  slab('mast.bracket', bracket, ENCLOSURE_Z - 4, ENCLOSURE_H + 8, { tone: 'lo' }, { steps: 2, bevel: 0, extra: Dots(screws, { size: 0.45 }) });
}

/** Caja del nodo: costura de la tapa, tornillos, placa de datos y ventana del LED. */
function box() {
  const seamZ = TOP - 5;
  const label = [
    [FRONT, BOX.y + 5, ENCLOSURE_Z + 5],
    [FRONT, BOX.y + 17, ENCLOSURE_Z + 5],
    [FRONT, BOX.y + 17, ENCLOSURE_Z + 13],
    [FRONT, BOX.y + 5, ENCLOSURE_Z + 13],
  ];
  const rules = [9, 6, 8].map((w, i) => k.segment([FRONT, BOX.y + 6.5, ENCLOSURE_Z + 11 - i * 2.4], [FRONT, BOX.y + 6.5 + w, ENCLOSURE_Z + 11 - i * 2.4], P)).join('');
  const screws = [
    [BOX.y + 2, seamZ + 2.5],
    [BOX.y + BOX.d - 2, seamZ + 2.5],
    [BOX.y + 2, ENCLOSURE_Z + 2],
    [BOX.y + BOX.d - 2, ENCLOSURE_Z + 2],
  ].map(([y, z]) => at([FRONT, y, z]));
  NODE.led = [FRONT, BOX.y + BOX.d - 6, ENCLOSURE_Z + 16];
  const window = Array.from({ length: 24 }, (_, i) => [FRONT, NODE.led[1] + Math.cos((i / 24) * Math.PI * 2) * 2, NODE.led[2] + Math.sin((i / 24) * Math.PI * 2) * 2]);
  NODE.box = slab('node.box', BOX, ENCLOSURE_Z, ENCLOSURE_H, { tone: 'hi' }, {
    steps: 3,
    bevel: 0.6,
    inner: Ln(k.sideSeam(BOX, seamZ, P, 3), { tone: 'lo' }),
    extra: Ln(path3(label, true), { tone: 'faint' }) + Ln(rules, { tone: 'lo', free: true }) + Ln(path3(window, true), { tone: 'lo' }) + Dots(screws, { size: 0.45 }),
    attrs: ' data-station="0"',
  });
}

/** Sensor de luz bajo su cúpula, en la tapa. */
function lightSensor() {
  const F = frameZ([CX, LIGHT_Y, TOP]);
  turned('light.ring', F, [[0, 3.2], [1, 3.2]], { tone: 'lo' }, { steps: 32 });
  turned('light.dome', frameZ([CX, LIGHT_Y, TOP + 1]), [[0, 2.4], [0.8, 2.3, 1], [1.8, 1.6, 1], [2.4, 0]], { tone: 'mid' }, { steps: 36, smooth: { slope: 0 } });
}

/** Antena Wi-Fi: conector, rótula y látigo con su punta. */
function antenna() {
  const base = [CX, ANTENNA.y, TOP];
  turned('antenna.sma', frameZ(base), [[0, 1.8], [1.8, 1.8]], { tone: 'lo' }, { steps: 6 });
  turned('antenna.knuckle', frameZ(G.add3(base, [0, 0, 1.8])), [[0, 1.5], [1.2, 1.6, 1], [2.4, 1.3]], { tone: 'mid' }, { steps: 24 });
  turned('antenna.whip', frameZ(G.add3(base, [0, 0, 4.2])), [[0, 1.3], [ANTENNA.length * 0.15, 1.2], [ANTENNA.length, 0.75]], { tone: 'hi' }, { steps: 20 });
  NODE.antenna = G.add3(base, [0, 0, 4.2 + ANTENNA.length]);
  d.ball('antenna.tip', G.add3(NODE.antenna, [0, 0, 0.6]), 1, { tone: 'hi' });
}

/** Abrigo de radiación: platos apilados con separadores, tapa y brazo al mástil. */
function shield() {
  for (let i = 0; i < SHIELD_PLATES; i += 1) {
    const z = SHIELD_Z + i * SHIELD_PITCH;
    post('shield.plate', [SHIELD.x, SHIELD.y], SHIELD.r, z, 0.8, { tone: 'mid' }, { steps: 48, bevel: 0.2 });
    if (i === SHIELD_PLATES - 1) break;
    for (let j = 0; j < 3; j += 1) {
      const angle = (j / 3) * Math.PI * 2 + 0.5;
      post('shield.spacer', [SHIELD.x + Math.cos(angle) * 5.6, SHIELD.y + Math.sin(angle) * 5.6], 0.5, z + 0.8, SHIELD_PITCH - 0.8, { tone: 'lo' }, { steps: 8 });
    }
  }
  const capZ = SHIELD_Z + (SHIELD_PLATES - 1) * SHIELD_PITCH + 0.8;
  post('shield.cap', [SHIELD.x, SHIELD.y], SHIELD.r + 0.6, capZ, 1.4, { tone: 'lo' }, { steps: 48, bevel: 0.3 });
  const arm = { x: MAST.x + MAST.w, y: SHIELD.y - 1.3, w: SHIELD.x - MAST.x - MAST.w, d: 2.6, r: 0.3 };
  slab('shield.arm', arm, capZ + 1.4, 2, { tone: 'mid' }, { steps: 2, bevel: 0.2, extra: Dots([at([SHIELD.x, SHIELD.y, capZ + 3.4])], { size: 0.5 }) });
  NODE.shield = [SHIELD.x, SHIELD.y, SHIELD_Z];
}

/** Dibuja el mástil, la caja, sus sensores y prensaestopas. */
export function node() {
  mast();
  box();
  lightSensor();
  antenna();
  shield();
  const side = BOX.y + BOX.d;
  NODE.glands = Object.fromEntries(
    SIDE_GLANDS.map(({ name, z, lane }) => [name, { end: gland(d, `gland.${name}`, G.frameOf([CX, side, z], [0, 1, 0], [1, 0, 0], [0, 0, 1]), 2, CLOSED).outside, lane: side + lane }]),
  );
  NODE.dhtGland = gland(d, 'gland.dht', frameZ([SHIELD.x, SHIELD.y, TOP]), 2, CLOSED).outside;
}
