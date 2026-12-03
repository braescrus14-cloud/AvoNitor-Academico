/**
 * El nodo: caja estanca sin tapa con la placa de montaje, el ESP32 DevKit, el módulo de
 * relé de un canal, los cables Dupont entre ambos, los conectores internos y los tres
 * prensaestopas de la pared derecha (temporizador, sonda y electroválvula).
 */
import { gland as glandOf } from '../../comun/gland.mjs';
import { k } from '../../comun/kit.mjs';
import * as drawingOf from '../draw.mjs';
import { Dots, Ln, at, frameX, post, slab, tube } from '../draw.mjs';
import { BACKPLATE, BACKPLATE_TOP, BOSS_R, BOX, BOX_FLOOR, BOX_TOP, BOX_WALL, ESP, GLAND, GLAND_Z, PCB_T, PCB_TOP, P, PCB_Z, RELAY, STANDOFF_H, WALL_X } from '../scene.mjs';

/** Paso de los pines de los conectores (2,54 mm). */
const PITCH = 2.54;
const HEADER_H = 2.5;
const DUPONT_H = 7;

/** Puntos donde la figura viva pinta los LED y desde donde salen los cables hacia afuera. */
export const NODE = {};

const rule = (plan, z, widths) =>
  Ln(widths.map((w, i) => k.lineOnTop([plan.x + 2, plan.y + 2.4 + i * 2.6], [plan.x + 2 + w, plan.y + 2.4 + i * 2.6], z, P)).join(''), { tone: 'lo', free: true });

function enclosure() {
  slab('box.floor', BOX, 0, BOX_FLOOR, { tone: 'lo' }, { steps: 3, bevel: 0.6 });
  const inner = { x: BOX.x + BOX_WALL, y: BOX.y + BOX_WALL, w: BOX.w - BOX_WALL * 2, d: BOX.d - BOX_WALL * 2 };
  const height = BOX_TOP - BOX_FLOOR;
  const groove = (plan) => Ln(k.planOutline({ ...plan, r: 0.3 }, BOX_TOP, P, 2), { tone: 'faint' });
  const walls = {
    back: { x: BOX.x, y: BOX.y, w: BOX.w, d: BOX_WALL, r: 0.3 },
    front: { x: BOX.x, y: BOX.y + BOX.d - BOX_WALL, w: BOX.w, d: BOX_WALL, r: 0.3 },
    left: { x: BOX.x, y: inner.y, w: BOX_WALL, d: inner.d, r: 0.3 },
    right: { x: BOX.x + BOX.w - BOX_WALL, y: inner.y, w: BOX_WALL, d: inner.d, r: 0.3 },
  };
  for (const [name, plan] of Object.entries(walls)) {
    const line = name === 'back' || name === 'front' ? { x: plan.x + 1.5, y: plan.y + 1.4, w: plan.w - 3, d: 0.2 } : { x: plan.x + 1.4, y: plan.y - 1.5, w: 0.2, d: plan.d + 3 };
    slab(`box.wall.${name}`, plan, BOX_FLOOR, height, { tone: 'mid' }, { steps: 2, bevel: 0.4, extra: groove(line) });
  }
  const bosses = [
    [inner.x + BOSS_R, inner.y + BOSS_R],
    [inner.x + inner.w - BOSS_R, inner.y + BOSS_R],
    [inner.x + BOSS_R, inner.y + inner.d - BOSS_R],
    [inner.x + inner.w - BOSS_R, inner.y + inner.d - BOSS_R],
  ];
  for (const [x, y] of bosses) {
    post('box.boss', [x, y], BOSS_R, BOX_FLOOR, BOX_TOP - 2 - BOX_FLOOR, { tone: 'mid' }, { steps: 24, extra: Ln(k.ring(x, y, 1.3, BOX_TOP - 2, P, 16), { tone: 'lo' }) + Dots([at([x, y, BOX_TOP - 2])], { size: 0.45 }) });
  }
}

function backplate() {
  const screws = k.corners(BACKPLATE, 3);
  slab('box.backplate', BACKPLATE, BOX_FLOOR, BACKPLATE_TOP - BOX_FLOOR, { tone: 'lo' }, {
    steps: 3,
    bevel: 0.4,
    extra: Ln(screws.map(([x, y]) => k.ring(x, y, 1.3, BACKPLATE_TOP, P, 14)).join(''), { tone: 'lo' }) + Dots(screws.map(([x, y]) => at([x, y, BACKPLATE_TOP])), { size: 0.45 }),
  });
}

function standoffs(plan) {
  for (const [x, y] of k.corners(plan, 2.4)) post('pcb.standoff', [x, y], 1.2, BACKPLATE_TOP, STANDOFF_H, { tone: 'lo' }, { steps: 6 });
}

function header(name, x, y, count, along = 'x') {
  const plan = along === 'x' ? { x, y, w: count * PITCH, d: HEADER_H, r: 0.2 } : { x, y, w: HEADER_H, d: count * PITCH, r: 0.2 };
  const pins = Array.from({ length: count }, (_, i) => (along === 'x' ? [x + PITCH * (i + 0.5), y + HEADER_H / 2] : [x + HEADER_H / 2, y + PITCH * (i + 0.5)]));
  slab(name, plan, PCB_TOP, HEADER_H, { tone: 'lo' }, { steps: 2, bevel: 0, extra: Dots(pins.map(([px, py]) => at([px, py, PCB_TOP + HEADER_H])), { size: 0.4, tone: 'hi' }) });
  return pins;
}

function esp32() {
  standoffs(ESP);
  const screws = k.corners(ESP, 2.4);
  slab('esp.pcb', ESP, PCB_Z, PCB_T, { tone: 'mid' }, { steps: 3, bevel: 0.3, extra: Ln(screws.map(([x, y]) => k.ring(x, y, 1.1, PCB_TOP, P, 12)).join(''), { tone: 'lo' }) });
  const substrate = { x: ESP.x + 3, y: ESP.y + 4.5, w: 25.5, d: 18, r: 0.4 };
  const can = { x: substrate.x + 7.4, y: substrate.y + 1, w: 17.6, d: 16, r: 0.5 };
  const feed = [can.x, substrate.y + 3];
  const meander = [feed];
  for (let i = 0; i < 5; i++) {
    const y = substrate.y + 3 + i * 2.6;
    meander.push([substrate.x + 1.2, y], [substrate.x + 1.2, y + 1.3], [can.x - 1, y + 1.3], [can.x - 1, y + 2.6]);
  }
  slab('esp.module', substrate, PCB_TOP, 0.8, { tone: 'mid' }, {
    steps: 2,
    bevel: 0,
    extra: Ln(k.onTop(meander, PCB_TOP + 0.8, P), { tone: 'lo' }) + Dots([at([...meander[meander.length - 1], PCB_TOP + 0.8])], { size: 0.45, tone: 'mid' }),
  });
  slab('esp.can', can, PCB_TOP + 0.8, 2.8, { tone: 'hi' }, { steps: 3, bevel: 0.5, extra: Ln(k.planOutline(k.insetPlan(can, 2), PCB_TOP + 3.6, P, 3), { tone: 'faint' }) + rule(k.insetPlan(can, 2.4), PCB_TOP + 3.6, [9, 6, 11]) });
  NODE.espPins = header('esp.header.far', ESP.x + 10, ESP.y + 0.8, 15);
  NODE.espNear = header('esp.header.near', ESP.x + 10, ESP.y + ESP.d - 0.8 - HEADER_H, 15);
  slab('esp.usb', { x: ESP.x + ESP.w - 5, y: ESP.y + ESP.d / 2 - 3.8, w: 6.2, d: 7.6, r: 0.6 }, PCB_TOP, 2.8, { tone: 'mid' }, { steps: 3, bevel: 0.3 });
  for (const y of [ESP.y + 5.2, ESP.y + ESP.d - 8.6]) {
    const x = ESP.x + ESP.w - 11;
    slab('esp.button', { x, y, w: 3.4, d: 3.4, r: 0.3 }, PCB_TOP, 1, { tone: 'lo' }, { steps: 2, bevel: 0 });
    post('esp.button.cap', [x + 1.7, y + 1.7], 0.9, PCB_TOP + 1, 0.7, { tone: 'hi' }, { steps: 12 });
  }
  const chip = { x: ESP.x + 31, y: ESP.y + 6, w: 5, d: 5, r: 0.2 };
  slab('esp.usb-bridge', chip, PCB_TOP, 0.9, { tone: 'lo' }, { steps: 2, bevel: 0, extra: Dots([at([chip.x + 0.8, chip.y + 0.8, PCB_TOP + 0.9])], { size: 0.35, tone: 'mid' }) });
  slab('esp.regulator', { x: ESP.x + 30, y: ESP.y + 15.5, w: 6.4, d: 3.6, r: 0.2 }, PCB_TOP, 1.6, { tone: 'lo' }, { steps: 2, bevel: 0 });
  const led = { x: ESP.x + 40, y: ESP.y + 12.6, w: 1.8, d: 1.2, r: 0.2 };
  NODE.ledWifi = { item: slab('esp.led', led, PCB_TOP, 0.6, { tone: 'lo' }, { steps: 2, bevel: 0 }), point: [led.x + led.w / 2, led.y + led.d / 2, PCB_TOP + 0.6] };
}

function relayModule() {
  standoffs(RELAY);
  slab('relay.pcb', RELAY, PCB_Z, PCB_T, { tone: 'mid' }, { steps: 3, bevel: 0.3 });
  NODE.relayPins = header('relay.header', RELAY.x + 1.4, RELAY.y + 5.5, 3, 'y');
  const opto = { x: RELAY.x + 6, y: RELAY.y + 3, w: 4.6, d: 6.4, r: 0.2 };
  slab('relay.opto', opto, PCB_TOP, 2, { tone: 'lo' }, { steps: 2, bevel: 0, extra: Dots([at([opto.x + 0.9, opto.y + 0.9, PCB_TOP + 2])], { size: 0.35, tone: 'mid' }) });
  slab('relay.transistor', { x: RELAY.x + 6.4, y: RELAY.y + 12, w: 3, d: 1.8, r: 0.6 }, PCB_TOP, 3, { tone: 'lo' }, { steps: 4, bevel: 0 });
  const body = { x: RELAY.x + 12, y: RELAY.y + 2.2, w: 19, d: 15.5, r: 0.8 };
  const top = PCB_TOP + 15.3;
  slab('relay.body', body, PCB_TOP, 15.3, { tone: 'hi' }, { steps: 3, bevel: 0.6, inner: Ln(k.sideSeam(body, PCB_TOP + 1.2, P, 3), { tone: 'faint' }), extra: Ln(k.planOutline(k.insetPlan(body, 1.6), top, P, 3), { tone: 'faint' }) + rule(k.insetPlan(body, 2.4), top, [12, 8, 10, 6]) });
  const block = { x: RELAY.x + RELAY.w - 7.5, y: RELAY.y + 2, w: 7, d: 16, r: 0.4 };
  const blockTop = PCB_TOP + 8;
  const screws = [3, 8, 13].map((dy) => [block.x + 3.5, block.y + dy]);
  NODE.terminals = screws.map(([, y]) => [block.x + block.w, y, PCB_TOP + 3.4]);
  slab('relay.terminal', block, PCB_TOP, 8, { tone: 'mid' }, {
    steps: 2,
    bevel: 0.4,
    extra:
      Ln(screws.map(([x, y]) => k.ring(x, y, 1.8, blockTop, P, 16) + k.lineOnTop([x - 1.2, y - 1.2], [x + 1.2, y + 1.2], blockTop, P)).join(''), { tone: 'mid' }) +
      Ln(NODE.terminals.map((point) => k.sideRing(point, 1.1, 'x', P, 14)).join(''), { tone: 'lo' }),
  });
  const led = { x: RELAY.x + 4, y: RELAY.y + 15.6, w: 1.8, d: 1.2, r: 0.2 };
  NODE.ledRelay = { item: slab('relay.led', led, PCB_TOP, 0.6, { tone: 'lo' }, { steps: 2, bevel: 0 }), point: [led.x + led.w / 2, led.y + led.d / 2, PCB_TOP + 0.6] };
}

/** Prensaestopas de la pared derecha (ver `comun/gland.mjs`). */
const gland = (name, y) => glandOf(drawingOf, name, frameX([WALL_X, y, GLAND_Z]), BOX_WALL);

/** Conector JST sobre la placa de montaje: de ahí sale el cable de cada sensor hacia su prensaestopas. */
function jst(name, y) {
  const plan = { x: WALL_X - BOX_WALL - 14, y: y - 3.5, w: 5, d: 7, r: 0.4 };
  slab(name, plan, BACKPLATE_TOP, 5, { tone: 'hi' }, { steps: 2, bevel: 0.3, extra: Ln(k.planOutline(k.insetPlan(plan, 1), BACKPLATE_TOP + 5, P, 2), { tone: 'faint' }) });
  return [plan.x + plan.w, y, BACKPLATE_TOP + 2.5];
}

function wiring() {
  NODE.glands = Object.fromEntries(Object.entries(GLAND).map(([name, y]) => [name, gland(`gland.${name}`, y)]));
  for (const name of ['timer', 'probe']) {
    const from = jst(`jst.${name}`, GLAND[name]);
    const to = NODE.glands[name].inside;
    tube(`wire.${name}`, [from, [from[0] + 3, from[1], from[2]], [to[0] - 3, to[1], to[2]], to], 0.8, { tone: 'mid', limp: true, bend: 3 });
  }
  const terminal = NODE.terminals[1];
  const valve = NODE.glands.valve.inside;
  tube('wire.valve.inside', [terminal, [terminal[0] + 5, terminal[1], terminal[2]], [valve[0] - 8, valve[1], valve[2]], valve], 0.8, { tone: 'mid', limp: true, bend: 3.5 });

  const espPins = [5, 6, 7].map((i) => NODE.espNear[i]);
  const relayPins = NODE.relayPins;
  espPins.forEach(([x, y], i) => {
    const [rx, ry] = relayPins[i];
    const housingTop = PCB_TOP + HEADER_H + DUPONT_H;
    for (const [hx, hy] of [[x, y], [rx, ry]]) slab('dupont.housing', { x: hx - 1.25, y: hy - 1.25, w: 2.5, d: 2.5, r: 0.2 }, PCB_TOP + HEADER_H, DUPONT_H, { tone: 'lo' }, { steps: 2, bevel: 0 });
    // Los tres cables van juntos como una cinta: suben, corren por encima del borde del
    // ESP32 y bajan sobre el conector del relé, sin pasar por encima del relé.
    const lift = housingTop + 3 + i * 1.1;
    tube(`dupont.${i}`, [[x, y, housingTop], [x, y, lift], [rx, y, lift], [rx, ry, lift], [rx, ry, housingTop]], 0.45, { tone: 'mid', limp: true, bend: 3, bundle: 'dupont' });
  });
}

/** Dibuja el nodo completo (registra sus ítems en el recorder). */
export function node() {
  enclosure();
  backplate();
  esp32();
  relayModule();
  wiring();
}
