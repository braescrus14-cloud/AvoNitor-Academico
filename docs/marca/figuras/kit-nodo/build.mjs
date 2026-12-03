/**
 * Genera la figura «Kit del nodo» de la vista Nodos con el kit de /anatomy.
 *
 *   node build.mjs                    escribe apps/web/src/features/devices/kit/node-kit.svg
 *   node build.mjs --preview <html>   escribe una página suelta para revisarla con las
 *                                     herramientas del skill (capture, lines); `--dark`
 *
 * Es el kit tal como se monta en el campo, con las mismas piezas de «Recorrido de un dato»
 * (bloque de tierra con el aguacate y las sondas, el nodo en su mástil con la antena, el
 * sensor de luz y el abrigo del DHT22, y la electroválvula), sin el router ni el celular.
 *
 * Lo vivo no se anima con JavaScript: cada parte lee variables CSS que la web pone por nodo
 * (`--kit-led`, `--kit-soil` de 0 a 1, `--kit-irrigating` 0 o 1), así un solo SVG sirve de
 * símbolo para todas las tarjetas. Las piezas que se pueden tocar llevan `data-hotspot`.
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { bench } from '../comun/bench.mjs';
import { A, k } from '../comun/kit.mjs';
import { R, at, d } from '../recorrido-dato/draw.mjs';
import { fieldCables } from '../recorrido-dato/parts/cables.mjs';
import { NODE, node } from '../recorrido-dato/parts/node.mjs';
import { SOIL_LIVE, soil } from '../recorrido-dato/parts/soil.mjs';
import { VALVE_LIVE, valve } from '../recorrido-dato/parts/valve.mjs';
import { FOOT_H, MAST, MAST_TOP, P, PLATE_H, SOIL, SOIL_TOP, TRAY_H } from '../recorrido-dato/scene.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, '..', '..', '..', '..');
const WEB = join(ROOT, 'apps', 'web', 'src', 'features', 'devices', 'kit');
const OUT = join(WEB, 'node-kit.svg');
const STYLES = [join(ROOT, 'apps', 'web', 'src', 'features', 'landing', 'figure-palette.css'), join(WEB, 'node-kit.css')];

/** Banco a la medida del kit: la tierra atrás y la electroválvula con su llave adelante. */
const PLATE = { x: -188, y: -74, w: 136, d: 120, r: 8 };

const back = bench(d, P, {
  plate: PLATE,
  thickness: PLATE_H,
  foot: FOOT_H,
  ruler: { x: PLATE.x + 12, y: PLATE.y + PLATE.d - 9, w: 60, d: 6, r: 1 },
  label: { x: PLATE.x + PLATE.w - 40, y: PLATE.y + PLATE.d - 18, w: 30, d: 13, r: 1.2 },
});
soil();
node();
valve();
fieldCables({ node: NODE, soil: SOIL_LIVE, valve: VALVE_LIVE });

A.settle(R, P);
R.items.sort((a, b) => a.key - b.key);

const round = (value) => Math.round(value * 100) / 100;

/** Lo vivo se pinta justo después de la pieza sobre la que está. */
const slots = new Map();
const after = (name, svg) => {
  const item = R.items.find((entry) => entry.name === name);
  if (!item) throw new Error(`No hay una pieza «${name}» para poner lo vivo encima.`);
  slots.set(item, (slots.get(item) ?? '') + svg);
};

// LED de estado del nodo: su color lo pone la web (`--kit-led`).
const [ledX, ledY] = at(NODE.led).map(round);
after('node.box', `<circle class="kit-led" data-part="led" cx="${ledX}" cy="${ledY}" r="1.3"/>`);

// Humedad del suelo vista por los vidrios de las dos caras que se ven (x = x1 y y = y1): una
// franja de agua que sube desde el fondo. La franja llena se recorta con su propio contorno y
// se baja según `--kit-soil`; como z en pantalla es solo un corrimiento vertical, la parte
// que queda es la franja hasta la altura de la humedad.
const [x0, y0, x1, y1] = [SOIL.x, SOIL.y, SOIL.x + SOIL.w, SOIL.y + SOIL.d];
const [bottom, top] = [TRAY_H + 0.6, SOIL_TOP - 0.6];
const band = k.pathOf([[x0, y1, bottom], [x1, y1, bottom], [x1, y0, bottom], [x1, y0, top], [x1, y1, top], [x0, y1, top]].map(at), true);
const bandHeight = round(at([x1, y1, bottom])[1] - at([x1, y1, top])[1]);
after(
  'soil.earth',
  `<clipPath id="kit-band-clip"><path d="${band}"/></clipPath>` +
    `<g clip-path="url(#kit-band-clip)"><path class="kit-moisture" data-part="moisture" d="${band}" style="transform: translateY(calc((1 - var(--kit-soil, 0)) * ${bandHeight}px))"/></g>` +
    `<path class="kit-wet" data-part="wet" d="${SOIL_LIVE.wet}"/>`,
);

/** Piezas que se pueden tocar: cada grupo de nombres es un sensor o un actuador del nodo. */
const HOTSPOTS = [
  ['soil', /^(probe\.|cable\.probe)/],
  ['air', /^(shield\.|gland\.dht|cable\.dht)/],
  ['light', /^light\./],
  ['valve', /^(valve\.|solenoid\.|tap\.|riser\.|outlet\.|cable\.valve|drip\.)/],
  ['node', /^(node\.|antenna\.|mast\.|gland\.)/],
];
const hotspotOf = (name) => HOTSPOTS.find(([, pattern]) => pattern.test(name))?.[0];

const groups = R.items.map((item) => {
  const spot = hotspotOf(item.name);
  return `<g class="it" data-name="${item.name}"${spot ? ` data-hotspot="${spot}"` : ''}${item.attrs ?? ''}>${item.svg}</g>${slots.get(item) ?? ''}`;
});

/** Del CSS del kit solo van las reglas de dibujo: los colores los pone `node-kit.css`. */
const drawingCss = k.ISO_CSS.replace(/\.iso\{[^}]*\}/, '')
  .replace(/\.iso\[data-theme="light"\]\{[^}]*\}/, '')
  .split('\n')
  .filter((line) => line.trim() && !/^\.iso-(figure|plate|legend|keys|key|swatch)|^@media \(max-width/.test(line.trim()))
  .join('');

// El encuadre se recorta al kit: la cámara es la de «Recorrido de un dato», que abarca
// también el router y el celular.
const frame = [...k.boxCorners(PLATE, -PLATE_H - FOOT_H, 0), [MAST.x, MAST.y, MAST_TOP + 4], [NODE.antenna[0], NODE.antenna[1], NODE.antenna[2] + 2]].map(at);
const PAD = 8;
const xs = frame.map(([x]) => x);
const ys = frame.map(([, y]) => y);
const box = [Math.min(...xs) - PAD, Math.min(...ys) - PAD, Math.max(...xs) - Math.min(...xs) + PAD * 2, Math.max(...ys) - Math.min(...ys) + PAD * 2].map(round);

const label =
  'Kit del nodo montado en el campo: el bloque de tierra con el aguacate y dos sondas de humedad, el nodo ESP32 en su mástil con la antena Wi-Fi, el sensor de luz y el abrigo del sensor de aire, y la electroválvula con su llave de paso.';
const geometry = { viewBox: box, bandHeight };
const svg = k
  .figureSvg({ width: box[2], height: box[3], label, body: [`<style>${drawingCss}</style>`, back, ...groups], className: 'node-kit-svg' })
  .replace(/viewBox="[^"]*"/, `viewBox="${box.join(' ')}"`)
  .replace('<svg ', `<svg data-geometry='${JSON.stringify(geometry)}' `);

writeFileSync(OUT, `${svg}\n`);
console.log('escribió', OUT, `${(svg.length / 1024).toFixed(0)} KB`, `${R.items.length} ítems`, `viewBox ${box.join(' ')}`);

const previewAt = process.argv.indexOf('--preview');
if (previewAt > 0) {
  const target = process.argv[previewAt + 1];
  const theme = process.argv.includes('--dark') ? 'dark' : 'light';
  const tokens = STYLES.map((file) => readFileSync(file, 'utf8')).join(' ');
  const state = process.argv.includes('--irrigating') ? '--kit-irrigating: 1;' : '';
  const body = `<style>${tokens} body{background:var(--anatomy-paper)} :root{--ok:#2e7d32;--danger:#c62828;--warning:#b26a00;--color-brand-700:#2e7d32;--color-leaf-300:#9ccc65;--color-teal-700:#00796b;--color-teal-300:#4db6ac}</style><div class="iso-plate"><div class="node-kit anatomy-figure" data-theme="${theme}" style="--kit-soil: 0.62; --kit-led: var(--ok); ${state}">${svg}</div></div>`;
  writeFileSync(target, k.pageHtml({ title: 'Kit del nodo', theme, body, width: 640 }));
  console.log('vista previa', target);
}

A.auditOrExit(R, P);
