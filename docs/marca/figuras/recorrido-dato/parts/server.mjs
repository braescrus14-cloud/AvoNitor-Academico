/**
 * El rincón del servidor: la regleta con sus tomas e interruptor, el router Wi-Fi con sus
 * dos antenas y sus LED, y el servidor donde corre el modelo (rejillas, LED de actividad,
 * botón de encendido y ventilador arriba). Un cable de red los une y cada uno se enchufa a
 * la regleta.
 */
import { G, k } from '../../comun/kit.mjs';
import { Dots, Ln, at, disc, frameY, path3, post, slab } from '../draw.mjs';
import { P, ROUTER, ROUTER_H, ROUTER_Z, SERVER, SERVER_H, SERVER_Z, STRIP, STRIP_H } from '../scene.mjs';

/** Puntos del rincón que usan los cables, la ruta del dato y la figura viva. */
export const SERVER_LIVE = {};

const SOCKETS = 4;
/** Ranura cerrada en una cara vertical de normal +y, de `z0` a `z1`. */
const slotOnY = (x, y, z0, z1, w = 1.2) => path3([[x, y, z0], [x + w, y, z0], [x + w, y, z1], [x, y, z1]], true);

function feet(plan, z, name) {
  for (const [x, y] of k.corners(plan, 4)) post(name, [x, y], 1.4, 0, z, { tone: 'lo' }, { steps: 14 });
}

function strip() {
  const pitch = (STRIP.w - 26) / SOCKETS;
  SERVER_LIVE.sockets = Array.from({ length: SOCKETS }, (_, i) => [STRIP.x + 20 + pitch * (i + 0.5), STRIP.y + STRIP.d / 2, STRIP_H]);
  const outlines = SERVER_LIVE.sockets.map(([x, y]) => k.planOutline({ x: x - 4, y: y - 3.4, w: 8, d: 6.8, r: 1.6 }, STRIP_H, P, 3)).join('');
  const pins = SERVER_LIVE.sockets.flatMap(([x, y]) => [at([x - 1.6, y, STRIP_H]), at([x + 1.6, y, STRIP_H])]);
  slab('strip.body', STRIP, 0, STRIP_H, { tone: 'mid' }, { steps: 3, bevel: 0.6, inner: Ln(k.sideSeam(STRIP, 2, P, 3), { tone: 'faint' }), extra: Ln(outlines, { tone: 'lo' }) + Dots(pins, { size: 0.5 }) });
  slab('strip.switch', { x: STRIP.x + 4, y: STRIP.y + 2.6, w: 8, d: 4.8, r: 0.8 }, STRIP_H, 1.6, { tone: 'hi' }, { steps: 3, bevel: 0.3 });
}

/** Enchufe en una toma de la regleta; su cable sale por arriba. */
function plug(name, socket) {
  const [x, y] = socket;
  slab(name, { x: x - 3.2, y: y - 3, w: 6.4, d: 6, r: 1.4 }, STRIP_H, 5, { tone: 'lo' }, { steps: 3, bevel: 0.4 });
  return [x, y, STRIP_H + 5];
}

function router() {
  feet(ROUTER, ROUTER_Z, 'router.foot');
  const front = ROUTER.y + ROUTER.d;
  const leds = Array.from({ length: 5 }, (_, i) => [ROUTER.x + 8 + i * 4, front, ROUTER_Z + 3.6]);
  const vents = Array.from({ length: 7 }, (_, i) => k.planOutline({ x: ROUTER.x + 12 + i * 3, y: ROUTER.y + 5, w: 1.2, d: 10, r: 0.6 }, ROUTER_Z + ROUTER_H, P, 3)).join('');
  SERVER_LIVE.routerLed = leds[0];
  slab('router.body', ROUTER, ROUTER_Z, ROUTER_H, { tone: 'mid' }, {
    steps: 4,
    bevel: 0.8,
    inner: Ln(k.sideSeam(ROUTER, ROUTER_Z + 2, P, 4), { tone: 'faint' }),
    extra: Ln(vents, { tone: 'lo' }) + Dots(leds.slice(1).map(at), { size: 0.55 }),
    attrs: ' data-station="1"',
  });
  SERVER_LIVE.antennas = [ROUTER.x + 6, ROUTER.x + ROUTER.w - 6].map((x, i) => {
    const y = ROUTER.y + 3;
    const top = ROUTER_Z + ROUTER_H;
    disc(`router.hinge.${i}`, G.frameOf([x, y, top + 1.6], [1, 0, 0], [0, 1, 0], [0, 0, 1]), -2, 2, 1.6, { tone: 'lo' }, { steps: 20 });
    slab(`router.antenna.${i}`, { x: x - 1.6, y: y - 1, w: 3.2, d: 2, r: 0.9 }, top + 3.2, 26, { tone: 'mid' }, { steps: 3, bevel: 0.3 });
    return [x, y, top + 29.2];
  });
  SERVER_LIVE.routerPort = [ROUTER.x + ROUTER.w, ROUTER.y + 6, ROUTER_Z + 3.5];
  SERVER_LIVE.routerBack = [ROUTER.x + ROUTER.w / 2, ROUTER.y, ROUTER_Z + 3.5];
}

/** Caras del servidor: rejillas, placa, agujeros del costado y ventilador arriba. */
function serverFaces(front, side, top) {
  const slots = Array.from({ length: 6 }, (_, i) => slotOnY(SERVER.x + 14 + i * 3, front, SERVER_Z + 8, SERVER_Z + 30)).join('');
  const label = path3([[SERVER.x + 14, front, SERVER_Z + 34], [SERVER.x + 32, front, SERVER_Z + 34], [SERVER.x + 32, front, SERVER_Z + 41], [SERVER.x + 14, front, SERVER_Z + 41]], true);
  const rules = [12, 8].map((w, i) => k.segment([SERVER.x + 15.5, front, SERVER_Z + 39 - i * 2.6], [SERVER.x + 15.5 + w, front, SERVER_Z + 39 - i * 2.6], P)).join('');
  const holes = [];
  for (let row = 0; row < 7; row += 1) for (let col = 0; col < 9; col += 1) holes.push(at([side, SERVER.y + 8 + col * 3.2, SERVER_Z + 10 + row * 3.2]));
  const [fx, fy] = [SERVER.x + SERVER.w / 2, SERVER.y + SERVER.d / 2];
  const spokes = Array.from({ length: 8 }, (_, i) => {
    const angle = (i / 8) * Math.PI * 2;
    return k.lineOnTop([fx + Math.cos(angle) * 4, fy + Math.sin(angle) * 4], [fx + Math.cos(angle) * 10, fy + Math.sin(angle) * 10], top, P);
  }).join('');
  const grille = [10, 7, 4].map((r) => k.ring(fx, fy, r, top, P, 48)).join('') + spokes;
  const screws = k.corners({ x: fx - 12, y: fy - 12, w: 24, d: 24 }, 0).map(([x, y]) => at([x, y, top]));
  return Ln(slots, { tone: 'lo' }) + Ln(label, { tone: 'faint' }) + Ln(rules, { tone: 'lo', free: true }) + Dots(holes, { size: 0.42, tone: 'lo' }) + Ln(grille, { tone: 'lo' }) + Dots(screws, { size: 0.45 });
}

function server() {
  feet(SERVER, SERVER_Z, 'server.foot');
  const front = SERVER.y + SERVER.d;
  SERVER_LIVE.leds = [0, 1, 2].map((i) => [SERVER.x + 6, front, SERVER_Z + 30 - i * 4]);
  slab('server.case', SERVER, SERVER_Z, SERVER_H, { tone: 'hi' }, { steps: 3, bevel: 0.8, extra: serverFaces(front, SERVER.x + SERVER.w, SERVER_Z + SERVER_H), attrs: ' data-station="1"' });
  disc('server.button', frameY([SERVER.x + 6, front, SERVER_Z + 40]), 0, 0.8, 2, { tone: 'lo' }, { steps: 24 });
  SERVER_LIVE.port = [SERVER.x, SERVER.y + 28, SERVER_Z + 4];
  SERVER_LIVE.serverBack = [SERVER.x + SERVER.w / 2, SERVER.y, SERVER_Z + 8];
  SERVER_LIVE.anchor = [SERVER.x + SERVER.w / 2, front, SERVER_Z + 24];
}

/** Conector RJ45 con su capuchón, saliendo de una cara a lo largo de `direction` (±x). */
function rj45(name, port, direction) {
  const [x, y, z] = port;
  const plan = direction > 0 ? { x, y: y - 1.8, w: 4, d: 3.6, r: 0.4 } : { x: x - 4, y: y - 1.8, w: 4, d: 3.6, r: 0.4 };
  slab(name, plan, z - 1.6, 3.2, { tone: 'hi' }, { steps: 2, bevel: 0.2 });
  return [x + direction * 4, y, z];
}

/** Dibuja la regleta, el router y el servidor con sus conectores. */
export function serverCorner() {
  strip();
  router();
  server();
  SERVER_LIVE.ethernet = [rj45('router.rj45', SERVER_LIVE.routerPort, 1), rj45('server.rj45', SERVER_LIVE.port, -1)];
  SERVER_LIVE.plugs = [plug('strip.plug.router', SERVER_LIVE.sockets[0]), plug('strip.plug.server', SERVER_LIVE.sockets[2]), plug('strip.plug.phone', SERVER_LIVE.sockets[3])];
}
