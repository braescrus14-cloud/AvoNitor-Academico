/**
 * Genera la figura «Estación de riego» de la presentación con el kit de /anatomy.
 *
 *   node build.mjs                    escribe apps/web/src/features/landing/safety/station.svg
 *   node build.mjs --audit            además prueba la geometría (choques, apoyos, orden)
 *   node build.mjs --preview <html>   escribe una página suelta para revisarla con las
 *                                     herramientas del skill (capture, lines)
 *
 * El SVG lleva las piezas estáticas en orden de pintado, ganchos `data-part` para lo que se
 * mueve y en `data-geometry` los puntos que la figura viva necesita para pintar agujas,
 * paletas y gotas con la misma cámara.
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { A, k } from '../comun/kit.mjs';
import { R, at } from './draw.mjs';
import { HEIGHT, P, WIDTH } from './scene.mjs';
import { bench } from './parts/bench.mjs';
import { cables } from './parts/cables.mjs';
import { LINE, waterLine } from './parts/line.mjs';
import { NODE, node } from './parts/node.mjs';
import { POT_LIVE, potAndTree } from './parts/pot.mjs';
import { power } from './parts/power.mjs';
import { TIMER_LIVE, timer } from './parts/timer.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, '..', '..', '..', '..');
const OUT = join(ROOT, 'apps', 'web', 'src', 'features', 'landing', 'safety', 'station.svg');
/** Hojas de estilo de la figura en la web, para que la vista previa se vea igual. */
const STYLES = [join(ROOT, 'apps', 'web', 'src', 'features', 'landing', 'figure-palette.css'), join(ROOT, 'apps', 'web', 'src', 'features', 'landing', 'safety', 'station.css')];

const back = bench();
node();
power();
const dripFrom = waterLine();
potAndTree();
timer();
cables(dripFrom);

A.settle(R, P);
R.items.sort((a, b) => a.key - b.key);

const round = (value) => Math.round(value * 100) / 100;
const flat = (point) => at(point).map(round);
const led = (part, { point }) => {
  const [cx, cy] = flat(point);
  return `<circle class="station-led" data-part="${part}" cx="${cx}" cy="${cy}" r="1.3"/>`;
};

/** Lo vivo se pinta justo después de la pieza sobre la que está. */
const slots = new Map([
  [NODE.ledWifi.item, led('led-wifi', NODE.ledWifi)],
  [NODE.ledRelay.item, led('led-relay', NODE.ledRelay)],
]);
const after = (name, svg) => {
  const item = R.items.find((entry) => entry.name === name);
  slots.set(item, (slots.get(item) ?? '') + svg);
};
after('gauge.case', '<path class="iso-line station-needle" data-part="gauge-needle" data-free="" d=""/>');
const flowRing = k.onTop(k.circleRing(LINE.flow.centre[0], LINE.flow.centre[1], LINE.flow.window - 0.2, 48), LINE.flow.centre[2], P, true);
after('flow.bezel', `<path class="station-water" data-part="flow-water" d="${flowRing}"/><path class="iso-line" data-tone="mid" data-part="flow-blades" data-free="" d=""/>`);
after('timer.dial', '<path class="iso-line station-needle" data-part="timer-needle" data-free="" d=""/>');
const lastOf = (...names) => R.items.reduce((best, item) => (names.some((name) => item.name.startsWith(name)) && (!best || R.items.indexOf(item) > R.items.indexOf(best)) ? item : best), null);
const dropsAfter = lastOf('pot.rim', 'stake.nozzle', 'stake.dripper', 'pot.soil');
slots.set(dropsAfter, (slots.get(dropsAfter) ?? '') + '<g class="station-drops" data-part="drops"><path/><path/><path/></g>');

const groups = R.items.map((item) => `<g class="it" data-name="${item.name}"${item.attrs ?? ''}>${item.svg}</g>${slots.get(item) ?? ''}`);

const geometry = {
  projection: P,
  gauge: { ...LINE.gauge, from: LINE.gaugeFrom, span: LINE.gaugeSpan, maxBar: 4 },
  flow: LINE.flow,
  timer: TIMER_LIVE.dial,
  drop: POT_LIVE.drop,
};

/** Del CSS del kit solo van las reglas de dibujo: los colores los pone `station.css`. */
const drawingCss = k.ISO_CSS.replace(/\.iso\{[^}]*\}/, '')
  .replace(/\.iso\[data-theme="light"\]\{[^}]*\}/, '')
  .split('\n')
  .filter((line) => line.trim() && !/^\.iso-(figure|plate|legend|keys|key|swatch)|^@media \(max-width/.test(line.trim()))
  .join('');

const label =
  'Banco de prueba de una estación de riego: la caja del nodo abierta con el ESP32 y el módulo de relé, una línea de agua con llave de bola, filtro, manómetro, electroválvula, flujómetro de paletas y reductor al tubo de goteo, una maceta con un aguacate joven, el gotero y la sonda de humedad, y un temporizador de cuadrante con lo que falta de la orden de riego.';
const svg = k
  .figureSvg({ width: WIDTH, height: HEIGHT, label, body: [`<style>${drawingCss}</style>`, back, ...groups], className: 'station-svg' })
  .replace('<svg ', `<svg data-geometry='${JSON.stringify(geometry, (key, value) => (typeof value === 'number' ? round(value) : value))}' `);

writeFileSync(OUT, `${svg}\n`);
console.log('escribió', OUT, `${(svg.length / 1024).toFixed(0)} KB`, `${R.items.length} ítems`);

const previewAt = process.argv.indexOf('--preview');
if (previewAt > 0) {
  const target = process.argv[previewAt + 1];
  const theme = process.argv.includes('--dark') ? 'dark' : 'light';
  const tokens = STYLES.map((file) => readFileSync(file, 'utf8')).join(' ');
  const body = `<style>${tokens} body{background:var(--anatomy-paper)}</style><div class="iso-plate station-preview"><div class="safety-station anatomy-figure" data-theme="${theme}">${svg}</div></div>`;
  writeFileSync(target, k.pageHtml({ title: 'Estación de riego', theme, body, width: 760 }));
  console.log('vista previa', target);
}

// Revisado a 8×: el tubo sale limpio de la cara del puerto de la electroválvula. El audit
// lo cuenta como cruce porque modela el extremo del tubo con una tapa que entra al puerto.
A.auditOrExit(R, P, { allow: [['solenoid.port.out', 'line.pipe*']] });
