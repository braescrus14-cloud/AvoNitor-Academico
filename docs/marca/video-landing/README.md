# Video de la presentación

Video de unos 84 s que abre la página de presentación (`apps/web`, ruta `/inicio`): la
consola real de AvoNitor, en modo simulado, recorriendo un caso de la Finca UTS
(Piedecuesta) en ocho capítulos. Se arma con [HyperFrames](https://hyperframes.heygen.com)
y usa el logo y la paleta de [`LogoV1.jpeg`](../LogoV1.jpeg).

Los archivos que usa la web están en `apps/web/src/assets/landing/`:

| Archivo | Qué es |
|---|---|
| `avonitor-demo.mp4` | H.264, 1920 × 1080, 30 fps, sin audio |
| `avonitor-demo.webm` | VP9, la misma versión más liviana para los navegadores que la soportan |
| `avonitor-demo-poster.webp` | Cuadro de la consola que se ve mientras carga el video |

## Capítulos

| Inicio | Capítulo |
|---:|---|
| 0:00 | Portada con el logo |
| 0:03 | 01 · La finca en 3D, en vivo |
| 0:13 | 02 · Repase el día como un video |
| 0:22 | 03 · Cada nodo con su kit |
| 0:32 | 04 · Alertas que dicen qué revisar |
| 0:41 | 05 · El modelo recomienda cuándo regar |
| 0:53 | 06 · Riego con tiempo seguro |
| 1:02 | 07 · Cada variable, en cualquier periodo |
| 1:12 | 08 · Reportes listos para imprimir |
| 1:19 | Cierre |

Si cambian, hay que actualizar también los botones de capítulo de la presentación.

## Cómo regenerarlo

Requisitos: Node 22+, FFmpeg en el `PATH` y Chrome de Playwright (`npx playwright install
chromium`). Las herramientas no son dependencias del repositorio: se instalan aparte.

1. **Levantar la web en modo simulado** (`VITE_USE_MOCKS=true` en el `.env` de la raíz):
   `cd apps/web && npx vite --port 5179`.
2. **Grabar la consola.** Desde una carpeta con `playwright` instalado
   (`npm i playwright`):

   ```bash
   node <repo>/docs/marca/video-landing/record.mjs <repo>/docs/marca/video-landing/recording http://localhost:5179
   ```

   Entra con la cuenta de demostración «Administrador agrícola», salta la guía de primer
   uso, fija la hora a las 10:40 a. m. para que el mapa 3D salga de día y recorre la
   finca, la línea de tiempo, los nodos y la ficha de uno, alertas, análisis, riego,
   histórico y reportes. Usa la GPU (`--use-angle=d3d11`): sin
   ella el mapa sale negro. Guarda los cuadros del screencast y `chapters.json`.
3. **Armar los clips** (uno por capítulo, recortados y acelerados según `CLIP_EDITS`):

   ```bash
   node build-clips.mjs recording composition/clips
   ```

   Si se volvió a grabar, revise los tramos de `CLIP_EDITS` y, si cambian las duraciones,
   los `data-start`/`data-duration` de cada `<video>` y la lista `CHAPTERS` de
   `composition/index.html`.
4. **Copiar fuentes y logo** a `composition/assets/`:
   `fonts/inter-latin-wght-normal.woff2` y `fonts/bricolage-grotesque-latin-wght-normal.woff2`
   (de `apps/web/node_modules/@fontsource-variable/`) y `brand/logo-full-dark.webp` y
   `brand/logo-wordmark-dark.webp` (de `apps/web/src/assets/brand/`).
5. **Revisar y renderizar** desde `composition/`: `npm run check` y `npm run render`.
6. **Comprimir para la web** desde `composition/render/`:

   ```bash
   ffmpeg -i avonitor-demo-master.mp4 -c:v libx264 -preset veryslow -crf 26 -pix_fmt yuv420p -movflags +faststart -an avonitor-demo.mp4
   ffmpeg -i avonitor-demo-master.mp4 -c:v libvpx-vp9 -b:v 0 -crf 43 -row-mt 1 -deadline good -cpu-used 2 -an avonitor-demo.webm
   ffmpeg -ss 8.5 -i avonitor-demo-master.mp4 -frames:v 1 -vf scale=1600:-1 -c:v libwebp -quality 82 avonitor-demo-poster.webp
   ```

   y copiar los tres a `apps/web/src/assets/landing/`.

## Capturas de «Páginas de trabajo»

Las siete capturas de la baraja (`apps/web/src/assets/landing/pages/`) salen de la misma
web en modo simulado. Desde la carpeta con `playwright` instalado:

```bash
node <repo>/docs/marca/video-landing/capture-pages.mjs <carpeta-de-salida> http://localhost:5179
```

Abre una sesión nueva por página (ventana de 1440 × 900, con la misma hora fija del video para
que las fechas coincidan y el mapa 3D salga de día), deja cada una como la muestra la
presentación (el histórico compara dos nodos en 7 días; reportes abre uno) y guarda
`<página>.webp` a 1200 × 750. Se copian tal cual a `apps/web/src/assets/landing/pages/`.

`recording/`, `composition/clips/`, `composition/assets/` y `composition/render/` no se
suben al repositorio (`.gitignore`).
