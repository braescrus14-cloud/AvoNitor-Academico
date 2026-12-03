/**
 * Toma las capturas de «Páginas de trabajo» de la presentación (`apps/web/src/assets/landing/
 * pages/`) con la app en modo simulado, a la misma hora fija que el video. Cada página se
 * captura en una ventana de 1440 × 900 y se guarda en WebP a 1200 × 750.
 *
 * Uso (desde una carpeta donde esté instalado `playwright`, con FFmpeg en el PATH):
 *   node <repo>/docs/marca/video-landing/capture-pages.mjs <carpeta-de-salida> [url-base]
 */
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';

const require = createRequire(path.join(process.cwd(), 'noop.js'));
const { chromium } = require('playwright');

const OUT_DIR = path.resolve(process.argv[2] ?? 'pages');
const BASE_URL = process.argv[3] ?? 'http://localhost:5179';
/** La misma hora del video (`record.mjs`): media mañana, con el mapa 3D de día. */
const CAPTURE_TIME = new Date('2026-11-26T10:40:00-05:00');
const VIEWPORT = { width: 1440, height: 900 };
const OUTPUT_SIZE = '1200:750';
const WEBP_QUALITY = 82;
/** Espera para que terminen las animaciones de entrada y la escena 3D. */
const SETTLE_MS = 2500;
const SCENE_SETTLE_MS = 6000;

/** Espera hasta que `check` (que corre en la página) sea verdadero, o falla a los 20 s. */
async function waitUntil(page, check, timeoutMs = 20000) {
  const deadline = Date.now() + timeoutMs;
  while (!(await page.evaluate(check))) {
    if (Date.now() > deadline) throw new Error('La página no quedó lista para la captura');
    await page.waitForTimeout(250);
  }
}

/**
 * Página, cómo dejarla lista y cuánto bajar antes de capturar. El nombre del archivo es la
 * clave `preview` de `PLATFORM_FEATURES` (`features/landing/content.js`).
 */
const PAGES = [
  { name: 'console', path: '/', settleMs: SCENE_SETTLE_MS },
  { name: 'nodes', path: '/nodos' },
  { name: 'irrigation', path: '/riego' },
  { name: 'alerts', path: '/alertas', scrollY: 150 },
  { name: 'analysis', path: '/analisis' },
  {
    name: 'history',
    path: '/historico',
    scrollY: 165,
    prepare: async (page) => {
      await page.getByRole('radio', { name: '7 días' }).click();
      await page.getByRole('main').getByText('Nodo 02', { exact: true }).first().click();
      // La gráfica nueva entra con una animación (opacidad de 0 a 1): se espera a que termine.
      await waitUntil(page, () => {
        const panel = document.querySelector('.history-panel');
        const entering = panel?.querySelector('[style*="opacity"]');
        const visible = !entering || getComputedStyle(entering).opacity === '1';
        return Boolean(panel?.querySelector('svg path')) && visible;
      });
    },
  },
  {
    name: 'reports',
    path: '/reportes',
    prepare: async (page) => {
      await page.locator('.report-list__item').first().click();
    },
  },
];

fs.mkdirSync(OUT_DIR, { recursive: true });
const browser = await chromium.launch({
  // Sin GPU el mapa 3D sale negro.
  args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'],
});
/**
 * Sesión nueva para cada captura, como la abriría alguien: entra con la cuenta de demostración
 * y salta la guía. Todas llevan la misma hora fija, así las fechas coinciden entre capturas y
 * el mapa 3D sale de día. Reusar una pestaña o un contexto entre capturas dejaba en blanco la
 * gráfica del histórico.
 */
async function openPage() {
  const context = await browser.newContext({ viewport: VIEWPORT, deviceScaleFactor: 1 });
  const page = await context.newPage();
  await page.clock.install({ time: CAPTURE_TIME });
  page.on('pageerror', (error) => console.log('Error en la página:', error.message));
  await page.goto(`${BASE_URL}/login`);
  await page.getByRole('button', { name: /Administrador agrícola/ }).click();
  await page.waitForURL(`${BASE_URL}/`);
  await page.getByRole('button', { name: 'Saltar la guía' }).click();
  return page;
}

for (const item of PAGES) {
  const page = await openPage();
  await page.goto(`${BASE_URL}${item.path}`);
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(SETTLE_MS);
  if (item.prepare) {
    await item.prepare(page);
    await page.waitForTimeout(SETTLE_MS);
  }
  await page.evaluate((y) => window.scrollTo({ top: y, behavior: 'instant' }), item.scrollY ?? 0);
  await page.waitForTimeout(item.settleMs ?? SETTLE_MS);
  const png = path.join(OUT_DIR, `${item.name}.png`);
  await page.screenshot({ path: png });
  await page.context().close();
  execFileSync('ffmpeg', [
    '-y', '-loglevel', 'error', '-i', png,
    '-vf', `scale=${OUTPUT_SIZE}:flags=lanczos`,
    '-c:v', 'libwebp', '-quality', String(WEBP_QUALITY),
    path.join(OUT_DIR, `${item.name}.webp`),
  ]);
  fs.rmSync(png);
  console.log(`Captura ${item.name}.webp lista`);
}

await browser.close();
