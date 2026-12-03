/**
 * Genera la figura «Recorrido de un dato» de «Cómo funciona» con el kit de /anatomy.
 *
 *   node build.mjs                    escribe apps/web/src/features/landing/flow/bench.svg
 *   node build.mjs --audit            además prueba la geometría (choques, apoyos, orden)
 *   node build.mjs --preview <html>   escribe una página suelta para revisarla con las
 *                                     herramientas del skill (capture, lines); `--dark`
 *
 * El SVG lleva las piezas en orden de pintado, `data-station` en las piezas que se encienden
 * en cada paso (con ganchos `data-part` para los LED, la notificación y la tierra mojada)
 * y, en `data-geometry`, la ruta del dato en pantalla, dónde queda cada estación y a qué
 * largo de la ruta.
 */
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { A, k } from '../comun/kit.mjs';
import { R, at, d } from './draw.mjs';
import { bench } from '../comun/bench.mjs';
import { FOOT_H, HEIGHT, P, PLATE, PLATE_H, WIDTH } from './scene.mjs';
import { cables } from './parts/cables.mjs';
import { NODE, node } from './parts/node.mjs';
import { PHONE_LIVE, phone } from './parts/phone.mjs';
import { SERVER_LIVE, serverCorner } from './parts/server.mjs';
import { SOIL_LIVE, soil } from './parts/soil.mjs';
import { VALVE_LIVE, valve } from './parts/valve.mjs';
import { dataRoute, routeOnScreen } from './route.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, '..', '..', '..', '..');
const WEB = join(ROOT, 'apps', 'web', 'src', 'features', 'landing', 'flow');
const OUT = join(WEB, 'bench.svg');
/** Hojas de estilo de la figura en la web, para que la vista previa se vea igual. */
const STYLES = [join(WEB, '..', 'figure-palette.css'), join(WEB, 'bench.css')];

const back = bench(d, P, {
  plate: PLATE,
  thickness: PLATE_H,
  foot: FOOT_H,
  ruler: { x: -40, y: PLATE.y + PLATE.d - 9, w: 100, d: 6, r: 1 },
  label: { x: PLATE.x + PLATE.w - 60, y: PLATE.y + PLATE.d - 18, w: 40, d: 13, r: 1.2 },
});
soil();
node();
valve();
serverCorner();
phone();
const parts = { node: NODE, soil: SOIL_LIVE, valve: VALVE_LIVE, server: SERVER_LIVE, phone: PHONE_LIVE };
const routes = cables(parts);
const route = routeOnScreen(dataRoute(parts, routes));

A.settle(R, P);
R.items.sort((a, b) => a.key - b.key);

const round = (value) => Math.round(value * 100) / 100;
const led = (part, point, station) => {
  const [cx, cy] = at(point).map(round);
  return `<circle class="flow-led" data-part="${part}" data-station="${station}" cx="${cx}" cy="${cy}" r="1.2"/>`;
};

/** Lo vivo se pinta justo después de la pieza sobre la que está. */
const slots = new Map();
const after = (name, svg) => {
  const item = R.items.find((entry) => entry.name === name);
  if (!item) throw new Error(`No hay una pieza «${name}» para poner lo vivo encima.`);
  slots.set(item, (slots.get(item) ?? '') + svg);
};
after('node.box', led('led-node', NODE.led, 0));
after('router.body', led('led-router', SERVER_LIVE.routerLed, 1));
after('server.case', SERVER_LIVE.leds.map((point, i) => led(`led-server-${i}`, point, 1)).join(''));
after('phone.body', `<path class="flow-notice" data-part="notice" data-station="3" d="${PHONE_LIVE.notice}"/>${PHONE_LIVE.rules}`);
after('soil.earth', `<path class="flow-wet" data-part="wet" data-station="2" d="${SOIL_LIVE.wet}"/>`);

const groups = R.items.map((item) => `<g class="it" data-name="${item.name}"${item.attrs ?? ''}>${item.svg}</g>${slots.get(item) ?? ''}`);

/** Del CSS del kit solo van las reglas de dibujo: los colores los pone `bench.css`. */
const drawingCss = k.ISO_CSS.replace(/\.iso\{[^}]*\}/, '')
  .replace(/\.iso\[data-theme="light"\]\{[^}]*\}/, '')
  .split('\n')
  .filter((line) => line.trim() && !/^\.iso-(figure|plate|legend|keys|key|swatch)|^@media \(max-width/.test(line.trim()))
  .join('');

const label =
  'Maqueta del recorrido de un dato en AvoNitor: un bloque de tierra con un aguacate, dos sondas de humedad y el nodo ESP32 en su mástil con la antena y el abrigo del sensor de aire; la electroválvula que riega el bloque; el router y el servidor con el modelo; y el celular que recibe la alerta.';
const geometry = { route: route.d, stations: route.stations, lengths: route.lengths };
const svg = k
  .figureSvg({ width: WIDTH, height: HEIGHT, label, body: [`<style>${drawingCss}</style>`, back, ...groups], className: 'flow-bench-svg' })
  .replace('<svg ', `<svg data-geometry='${JSON.stringify(geometry, (key, value) => (typeof value === 'number' ? round(value) : value))}' `);

mkdirSync(WEB, { recursive: true });
writeFileSync(OUT, `${svg}\n`);
console.log('escribió', OUT, `${(svg.length / 1024).toFixed(0)} KB`, `${R.items.length} ítems`);

const previewAt = process.argv.indexOf('--preview');
if (previewAt > 0) {
  const target = process.argv[previewAt + 1];
  const theme = process.argv.includes('--dark') ? 'dark' : 'light';
  const tokens = STYLES.map((file) => readFileSync(file, 'utf8')).join(' ');
  const body = `<style>${tokens} body{background:var(--anatomy-paper)}</style><div class="iso-plate"><div class="flow-bench anatomy-figure" data-theme="${theme}">${svg}</div></div>`;
  writeFileSync(target, k.pageHtml({ title: 'Recorrido de un dato', theme, body, width: 760 }));
  console.log('vista previa', target);
}

A.auditOrExit(R, P);
