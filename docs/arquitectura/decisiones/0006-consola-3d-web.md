# 0006 · La web como consola con mapa 3D y línea de tiempo

**Estado:** propuesta · 2026-10-19 (pendiente de aprobación de la coordinación)

## Contexto
Con la actualización en vivo (ADR 0005) los datos ya cambian solos, pero las pantallas
seguían siendo listas de tarjetas: no se veía *dónde* pasa cada cosa en la finca ni *cómo*
llegó el cultivo a su estado actual. Para entender un riego o una alerta había que saltar
entre el panel, el histórico y el registro de riegos y armar la historia de memoria.

El equipo tomó como referencia las consolas de análisis forense de incidentes: mapa del
terreno en el centro, panel lateral con capas y detalle, y una línea de tiempo que se
puede reproducir y que mueve el mapa, las gráficas y el registro de eventos a la vez.

## Decisión
1. **Una sola vista de consola, «Finca» (`/`)**, para lo gráfico y el reporte general:
   el mapa 3D de la finca, un panel lateral (resumen, capas, clima) y, abajo, la línea de
   tiempo con gráficas sincronizadas y el registro de eventos. Las pantallas de trabajo
   (Nodos, Riego, Alertas, Análisis, Histórico, pH, Reportes, Sistema) son **páginas
   completas**: meter formularios, listas y controles en un panel de 360 px se veía y se
   usaba mal en tableta y portátil. Esas páginas muestran sus gráficas de las últimas
   24 h (`TrendCard`) y enlazan a la consola para reproducir el pasado. Todas comparten la
   barra superior con pestañas y contadores, y el nodo elegido.
   La consola solo ocupa la pantalla completa con ≥ 1200 × 720 px; en celular y tableta
   se apila (mapa, línea de tiempo, panel).
2. **Mapa 3D estilizado** con `three` 0.186, `@react-three/fiber` 9.8 y
   `@react-three/drei` 10.7. El relieve, los árboles, la red de riego y los lotes salen
   de las coordenadas de la finca y de los nodos (`lib/farmLayout.js`, con una semilla
   fija); no hay modelo 3D ni mapa real. El suelo se pinta con la humedad que miden los
   nodos (interpolación por distancia inversa, solo para dibujar).
3. **Línea de tiempo «en vivo y reproducción»**: arranca en vivo; se puede arrastrar o
   reproducir las últimas 24 h o 7 días. En reproducción el estado de cada nodo sale de la
   serie horaria (`GET /telemetry/history`) y del registro de órdenes
   (`GET /irrigation/commands`); no hace falta ningún endpoint nuevo. El estado de la
   consola vive en `app/ConsoleProvider.jsx` (`hooks/useConsole.js`).
4. **Carga diferida:** el mapa se descarga aparte. three.js va en su propio archivo
   (~740 kB minificado, ~187 kB comprimido), que el navegador guarda en caché entre
   versiones. Un plugin de `vite.config.js` falla la compilación si algún archivo del
   paquete inicial pasa de 500 kB.
5. **Sin WebGL** (equipos viejos, pruebas), el mapa cae al croquis 2D existente
   (`FieldMap`).

Descartado:
- **Mapa real (Leaflet/MapLibre con teselas):** necesita conexión a un proveedor de mapas
  y las teselas pesan en datos móviles; un croquis propio basta para ubicar dos lotes.
- **Toda la app como consola** (primera versión de esta propuesta): con el panel de
  360 px, riego, análisis e histórico quedaban apretados y en tableta el mapa se encogía
  demasiado. Se mantuvo solo para la vista general.
- **Una sola biblioteca de gráficas:** las gráficas de la consola son SVG propio
  (`TimeChart`) para no cargar Recharts en cada pestaña; Recharts sigue en el histórico.

## Consecuencias
- Tres dependencias nuevas en `apps/web` (three, @react-three/fiber, @react-three/drei).
  `@react-three/fiber` 9.8 pide React < 19.4: subir React exige subirla también.
- **Se aparta de la guía visual**, que pide estilo plano: el mapa tiene luz, sombras y
  sombreado por caras. Los colores salen de los tokens `--scene-*` de
  `styles/tokens.css`; la coordinación debe aprobar este uso o pedir uno más plano.
- La primera visita a la consola descarga ~270 kB comprimidos más; en celular las
  sombras se apagan y la resolución del lienzo se limita.
- El estado no se comunica solo por color en el mapa: cada nodo lleva una etiqueta con
  nombre, humedad, «Regando» y su número de alertas, y la escala de humedad dice sus
  extremos.
- La reproducción vive solo en la consola, que no tiene botones de acción: regar,
  resolver y analizar se hacen en sus páginas, siempre sobre el estado actual.
- Las salvaguardas del riego no cambian: la web solo envía las mismas órdenes que antes.
