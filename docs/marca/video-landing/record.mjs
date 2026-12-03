/**
 * Graba la consola real de AvoNitor (modo simulado) recorriendo un caso de uso de la Finca
 * UTS, para el video de la presentación. Guarda los cuadros del screencast de Chrome con su
 * marca de tiempo y un `chapters.json` con el inicio y el fin de cada capítulo; `build-clips.mjs`
 * los convierte en un clip a 30 fps por capítulo.
 *
 * Uso (desde una carpeta donde esté instalado `playwright`):
 *   node <repo>/docs/marca/video-landing/record.mjs <carpeta-de-salida> [url-base]
 */
import fs from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';

const require = createRequire(path.join(process.cwd(), 'noop.js'));
const { chromium } = require('playwright');

const OUT_DIR = path.resolve(process.argv[2] ?? 'recording');
const BASE_URL = process.argv[3] ?? 'http://localhost:5179';
/** Hora fija de la grabación: media mañana, para que el mapa 3D salga de día. */
const RECORDING_TIME = new Date('2026-11-26T10:40:00-05:00');
/**
 * Ventana de 1600 × 900: el screencast entrega cuadros del tamaño de la ventana (no del
 * dispositivo) y en el video la ventana ocupa unos 1600 px de ancho, así que queda 1:1.
 */
const VIEWPORT = { width: 1600, height: 900 };
const JPEG_QUALITY = 92;

const FRAMES_DIR = path.join(OUT_DIR, 'frames');
fs.rmSync(OUT_DIR, { recursive: true, force: true });
fs.mkdirSync(FRAMES_DIR, { recursive: true });

/** Cursor visible (el screencast no dibuja el del sistema) con una onda en cada clic. */
const CURSOR_SCRIPT = `
(() => {
  const install = () => {
    if (document.getElementById('rec-cursor')) return;
    const style = document.createElement('style');
    style.textContent = \`
      #rec-cursor { position: fixed; left: 0; top: 0; width: 30px; height: 30px; z-index: 2147483647;
        pointer-events: none; transform: translate(-100px, -100px); filter: drop-shadow(0 3px 6px rgb(0 0 0 / 35%)); }
      .rec-ripple { position: fixed; z-index: 2147483646; pointer-events: none; width: 18px; height: 18px;
        margin: -9px 0 0 -9px; border-radius: 50%; border: 3px solid #3fa02c; background: rgb(63 160 44 / 25%);
        animation: rec-ripple 600ms ease-out forwards; }
      @keyframes rec-ripple { to { transform: scale(3.4); opacity: 0; } }
    \`;
    document.head.appendChild(style);
    const cursor = document.createElement('div');
    cursor.id = 'rec-cursor';
    cursor.innerHTML = '<svg viewBox="0 0 24 24" width="30" height="30"><path d="M4 2.5 L4 19.5 L8.6 15.4 L11.6 22 L14.6 20.7 L11.7 14.2 L18 14.2 Z" fill="#ffffff" stroke="#0f2e14" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    document.body.appendChild(cursor);
    window.addEventListener('mousemove', (e) => {
      cursor.style.transform = 'translate(' + (e.clientX - 4) + 'px,' + (e.clientY - 2) + 'px)';
    }, true);
    window.addEventListener('mousedown', (e) => {
      const ripple = document.createElement('div');
      ripple.className = 'rec-ripple';
      ripple.style.left = e.clientX + 'px';
      ripple.style.top = e.clientY + 'px';
      document.body.appendChild(ripple);
      setTimeout(() => ripple.remove(), 700);
    }, true);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', install);
  else install();
})();
`;

const browser = await chromium.launch({
  args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'],
});
const context = await browser.newContext({ viewport: VIEWPORT, deviceScaleFactor: 1 });
const page = await context.newPage();
await page.clock.install({ time: RECORDING_TIME });
await page.addInitScript(CURSOR_SCRIPT);
page.on('pageerror', (error) => console.log('Error en la página:', error.message));

const cdp = await context.newCDPSession(page);
const frames = [];
cdp.on('Page.screencastFrame', async ({ data, metadata, sessionId }) => {
  const file = `f${String(frames.length).padStart(6, '0')}.jpg`;
  fs.writeFileSync(path.join(FRAMES_DIR, file), Buffer.from(data, 'base64'));
  frames.push({ file, t: metadata.timestamp });
  await cdp.send('Page.screencastFrameAck', { sessionId }).catch(() => {});
});

const wait = (ms) => page.waitForTimeout(ms);
const now = () => Date.now() / 1000;

/** Posición actual del ratón, para moverlo con aceleración y frenado como una mano. */
let mouse = { x: VIEWPORT.width / 2, y: VIEWPORT.height / 2 };
async function moveTo(x, y, durationMs = 700) {
  const steps = Math.max(8, Math.round(durationMs / 16));
  const from = { ...mouse };
  for (let i = 1; i <= steps; i += 1) {
    const t = i / steps;
    const eased = t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2;
    await page.mouse.move(from.x + (x - from.x) * eased, from.y + (y - from.y) * eased);
    await wait(16);
  }
  mouse = { x, y };
}

async function centerOf(locator) {
  await locator.scrollIntoViewIfNeeded();
  // La app desplaza con suavidad: se mide cuando la página ya se quedó quieta.
  await wait(450);
  const box = await locator.boundingBox();
  if (!box) throw new Error('No se encontró el elemento para mover el ratón');
  return { x: box.x + box.width / 2, y: box.y + box.height / 2 };
}

async function clickOn(locator, { pauseMs = 500, moveMs = 800 } = {}) {
  const { x, y } = await centerOf(locator);
  await moveTo(x, y, moveMs);
  // Si algo se movió mientras llegaba el ratón (una animación de entrada), se corrige.
  const settled = await centerOf(locator);
  if (Math.hypot(settled.x - x, settled.y - y) > 2) await moveTo(settled.x, settled.y, 250);
  await wait(220);
  await page.mouse.down();
  await wait(90);
  await page.mouse.up();
  await wait(pauseMs);
}

/**
 * Abre una pestaña de la barra superior. Antes espera a que se vayan los avisos (sonner los
 * pone arriba al centro, encima de las pestañas, y no se cierran mientras el ratón está encima).
 */
async function openTab(label, options) {
  const toasts = page.locator('[data-sonner-toast]');
  if (await toasts.count()) {
    await moveTo(mouse.x, Math.max(mouse.y, 420), 500);
    await toasts.first().waitFor({ state: 'detached', timeout: 10000 }).catch(() => {});
    await page.waitForFunction(() => !document.querySelector('[data-sonner-toast]'), null, { timeout: 10000 }).catch(() => {});
  }
  await clickOn(page.locator('.topbar__tab', { hasText: label }), options);
}

async function drag(fromX, fromY, toX, toY, durationMs = 1400) {
  await moveTo(fromX, fromY, 600);
  await page.mouse.down();
  await moveTo(toX, toY, durationMs);
  await page.mouse.up();
}

async function smoothScroll(deltaY, durationMs = 1200) {
  const steps = Math.round(durationMs / 30);
  for (let i = 0; i < steps; i += 1) {
    await page.mouse.wheel(0, deltaY / steps);
    await wait(30);
  }
}

const chapters = [];
async function chapter(id, title, run) {
  const start = now();
  await run();
  chapters.push({ id, title, start, end: now() });
  console.log(`Capítulo ${id} grabado (${(now() - start).toFixed(1)} s)`);
}

// Antes de grabar: entrar con la cuenta de demostración y dejar que la escena 3D cargue.
await page.goto(`${BASE_URL}/login`);
await page.getByRole('button', { name: /Administrador agrícola/ }).click();
await page.waitForURL(`${BASE_URL}/`);
// La guía de primer uso sale al entrar por primera vez: se salta para grabar la consola.
await page.getByRole('button', { name: 'Saltar la guía' }).click();
await page.locator('canvas').first().waitFor();
await wait(6000);
await page.mouse.move(mouse.x, mouse.y);

await cdp.send('Page.startScreencast', {
  format: 'jpeg',
  quality: JPEG_QUALITY,
  maxWidth: VIEWPORT.width,
  maxHeight: VIEWPORT.height,
  everyNthFrame: 1,
});
await wait(500);

await chapter('finca', 'La finca en 3D, en vivo', async () => {
  await wait(1200);
  const canvas = page.locator('canvas').first();
  const box = await canvas.boundingBox();
  // Girar el mapa arrastrando y acercarse con el botón de la escena.
  await drag(box.x + box.width * 0.62, box.y + box.height * 0.6, box.x + box.width * 0.42, box.y + box.height * 0.56, 1100);
  await wait(500);
  await clickOn(page.getByRole('button', { name: 'Acercar' }), { pauseMs: 900 });
  await clickOn(page.locator('.scene-label').first(), { pauseMs: 2400 });
  // El panel «Estado» resume la finca en tres tarjetas: atención, riego y conexión.
  await moveTo(1400, 220, 900);
  await wait(900);
  await moveTo(1400, 310, 500);
  await wait(900);
  await moveTo(1400, 400, 500);
  await wait(1100);
});

await chapter('linea-de-tiempo', 'Repase el día como un video', async () => {
  const speed = page.locator('select').first();
  await clickOn(speed, { pauseMs: 300 });
  await speed.selectOption({ label: '10 min/s' });
  await wait(500);
  const track = page.getByRole('slider', { name: 'Instante que se muestra' });
  const box = await track.boundingBox();
  // Se vuelve a las 8:30 de la mañana (y no más atrás) para que el mapa siga de día.
  await drag(box.x + box.width * 0.97, box.y + box.height / 2, box.x + box.width * 0.91, box.y + box.height / 2, 1400);
  await wait(800);
  await clickOn(page.getByRole('button', { name: 'Reproducir' }), { pauseMs: 4200 });
  await clickOn(page.getByRole('button', { name: 'En vivo' }), { pauseMs: 1200 });
});

await chapter('nodos', 'Cada nodo con su kit', async () => {
  await openTab('Nodos', { pauseMs: 1400 });
  await moveTo(420, 470, 900);
  await wait(1200);
  await clickOn(page.getByRole('button', { name: 'Ficha del nodo' }).or(page.getByRole('link', { name: 'Ficha del nodo' })).first(), { pauseMs: 1600 });
  await clickOn(page.getByRole('radio', { name: 'Suelo' }), { pauseMs: 1800 });
  await clickOn(page.getByRole('radio', { name: 'Válvula' }), { pauseMs: 1800 });
});

await chapter('alertas', 'Alertas que dicen qué revisar', async () => {
  await openTab('Alertas', { pauseMs: 1400 });
  // Arriba, las reglas que vigilan la finca; debajo, la bandeja con lo que crearon.
  await moveTo(300, 420, 800);
  await wait(900);
  await smoothScroll(420, 1100);
  await wait(500);
  await clickOn(page.getByText('La sonda del suelo parece trabada en Nodo 01').first(), { pauseMs: 2600 });
  await clickOn(page.getByRole('button', { name: 'Marcar vista' }).first(), { pauseMs: 1400 });
});

await chapter('analisis', 'El modelo recomienda cuándo regar', async () => {
  await openTab('Análisis', { pauseMs: 1400 });
  await clickOn(page.getByRole('button', { name: 'Analizar ahora' }), { pauseMs: 2600 });
  // El recorrido: de los sensores y el clima al modelo y su resultado.
  for (const stop of ['Sensores', 'Clima', 'Modelo', 'Resultado']) {
    await clickOn(page.getByRole('button', { name: new RegExp(stop) }).first(), { pauseMs: 1300 });
  }
});

await chapter('riego', 'Riego con tiempo seguro', async () => {
  // El análisis anterior abrió la válvula del Nodo 01 en modo automático: se ve su cuenta
  // regresiva y la bomba que la alimenta. Si no la abrió, se riega a mano.
  await openTab('Riego', { pauseMs: 300 });
  await page.locator('.switch').waitFor();
  await moveTo(500, 430, 900);
  await wait(1800);
  const regar = page.getByRole('button', { name: /^Regar 5 min/ });
  if (await regar.isVisible()) {
    await clickOn(regar, { pauseMs: 900 });
    const confirm = page.getByRole('button', { name: 'Confirmar riego' });
    if (await confirm.isVisible()) await clickOn(confirm, { pauseMs: 1200 });
  }
  await moveTo(500, 650, 800);
  await wait(2000);
  await moveTo(1100, 650, 900);
  await wait(1800);
  await smoothScroll(760, 1600);
  await wait(2200);
});

await chapter('historico', 'Cada variable, en cualquier periodo', async () => {
  await openTab('Histórico', { pauseMs: 300 });
  await page.getByRole('radio', { name: '24 h' }).waitFor();
  await wait(1000);
  await clickOn(page.getByRole('radio', { name: '24 h' }), { pauseMs: 1200 });
  await clickOn(page.getByRole('main').getByText('Nodo 02', { exact: true }).first(), { pauseMs: 1400 });
  await clickOn(page.getByRole('radio', { name: '7 días' }), { pauseMs: 1400 });
  await moveTo(560, 430, 700);
  await wait(700);
  await smoothScroll(520, 1300);
  await moveTo(900, 560, 900);
  await wait(1400);
});

await chapter('reportes', 'Reportes listos para imprimir', async () => {
  await openTab('Reportes', { pauseMs: 1400 });
  await clickOn(page.locator('.report-list__item').first(), { pauseMs: 1800 });
  await moveTo(1080, 230, 700);
  await wait(900);
  await moveTo(800, 600, 600);
  await smoothScroll(700, 1800);
  await wait(1600);
});

await cdp.send('Page.stopScreencast');
await wait(300);
fs.writeFileSync(
  path.join(OUT_DIR, 'chapters.json'),
  JSON.stringify({ frames, chapters }, null, 2),
);
console.log(`${frames.length} cuadros guardados en ${FRAMES_DIR}`);
await browser.close();
