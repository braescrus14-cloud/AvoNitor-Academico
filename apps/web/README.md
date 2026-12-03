# Web (`apps/web`)

Aplicación web de AvoNitor en **JavaScript + React + Vite**.

## Arrancar

```bash
cd apps/web
npm install
npm run dev        # http://localhost:5173 (la API debe estar en http://localhost:8000)
npm run lint
npm test
npm run build
```

La URL de la API se toma de `VITE_API_URL` en el `.env` de la raíz.

### Sin backend (datos simulados)

Con `VITE_USE_MOCKS=true` en el `.env` de la raíz, las llamadas las responde
`src/lib/api/mockServer.js` con la forma de [`docs/diseno/datos-api.md`](../../docs/diseno/datos-api.md).
El simulador no cubre todos los endpoints: le faltan, entre otros, `GET /auth/me`, las
ediciones (`PATCH /users/{id}`, `PATCH /farms/{id}`, `PATCH` y `DELETE` de lotes,
`PATCH /devices/{id}`, `POST` y `PATCH /water/pumps`), el levantamiento
(`/farms/{id}/features`), el kit de los nodos (`/system/kit-catalog`, `/system/kits`),
`GET /weather/forecast` y las descargas en CSV; ahí responde `404`.
Cualquier correo y contraseña sirven para entrar; la pantalla de inicio lo avisa y trae un
botón **Entrar con la cuenta demo**. Para verla en el celular, en la misma red:

```bash
npm run dev -- --host
```

Si un endpoint cambia, se actualizan en el mismo PR `datos-api.md` y el simulador.

El simulador también corre **en producción** en un solo lugar: la consola de demostración
de la presentación (`/inicio`, `features/landing/demo.js`), porque quien la visita no
tiene sesión para leer la API real. Se descarga aparte y sus consultas van bajo la clave
`demo`; el resto de la app nunca lo usa si `VITE_USE_MOCKS` no está activo.

### Modo en vivo

La interfaz se actualiza sola mientras la pantalla está abierta
([ADR 0005](../../docs/arquitectura/decisiones/0005-actualizacion-en-vivo-web.md)):

- Las consultas que muestran el estado de la finca (nodos, alertas, recomendaciones,
  riego, análisis, sensores) se repiten cada `LIVE_REFRESH_MS` (5 s, en `src/lib/live.js`).
  TanStack Query las pausa cuando la pestaña no está visible.
- Las gráficas en vivo piden a `GET /telemetry/recent` solo las lecturas nuevas (`after`)
  y las unen a las que ya tienen (`mergeRecentReadings`).
- El simulador (`src/lib/api/mockLive.js`) avanza con el reloj real: genera una lectura
  cada 5 s con `seq`, pierde ~2 % de los paquetes, el riego sube la humedad del suelo, el
  Nodo 02 se reconecta a los 90 s, el modelo corre cada `schedule_minutes` y, en modo
  automático, riega cuando recomienda. Las alertas nuevas aparecen como aviso en
  cualquier pantalla.
- Componentes de apoyo en `src/components/ui/`: `LiveIndicator`, `TimeAgo`, `Sparkline`,
  `TrendDelta`, `SignalBars` y `NextRunCountdown`.

### Consola y mapa 3D

La vista general (`/`) es una consola con mapa 3D y línea de tiempo; el resto son páginas
completas ([ADR 0006](../../docs/arquitectura/decisiones/0006-consola-3d-web.md),
[`docs/diseno/consola.md`](../../docs/diseno/consola.md)):

- `app/AppLayout.jsx` arma la barra superior (`ConsoleTopBar`), el mapa en `/` y, en
  celular, la barra inferior. `app/ConsoleProvider.jsx` guarda el estado compartido (nodo elegido,
  capas, vista 2D/3D, vista del nodo y línea de tiempo); se lee con `hooks/useConsole.js`
  o, junto con los datos de la ventana y el estado de cada nodo en ese instante, con
  `hooks/useConsoleData.js`.
- La consola (`features/dashboard/DashboardPage.jsx`) devuelve un `ConsoleView`
  (`components/ui/`) con su panel (`inspector`), sus gráficas (`charts`, armadas con
  `lib/consoleCharts.js`) y su registro (`EventLog`). Las páginas muestran las mismas
  gráficas en una sección propia con `TrendCard` (ventana de 1 h a 7 días, una gráfica
  grande por variable con `TrendChart` y una tarjeta por nodo).
- El mapa vive en `features/devices/scene/` y se carga aparte (`FarmStage`). Usa three.js
  con @react-three/fiber y drei; el croquis sale de `lib/farmLayout.js` y los colores de
  los tokens `--scene-*`. Sin WebGL se muestra `FieldMap`.
- La reproducción lee la serie horaria y el registro de órdenes (`lib/timeline.js`); el
  simulador genera ese pasado en `lib/api/mockHistory.js`.
- three.js va en su propio archivo (~740 kB) y se descarga al abrir la consola.
  `vite.config.js` falla la compilación si un archivo del paquete inicial pasa de 500 kB.
- La figura de «Riego seguro» (`features/landing/safety/station.svg`, unos 120 kB con
  gzip) también se descarga aparte, al acercarse a la sección. Se genera con
  `docs/marca/figuras/estacion-riego/build.mjs` y no se edita a mano.
- La maqueta de «Cómo funciona» (`features/landing/flow/bench.svg`, unos 85 kB con gzip)
  también se descarga aparte. Se genera con `docs/marca/figuras/recorrido-dato/build.mjs`
  y no se edita a mano.

## Pantallas

El diseño de cada pantalla está en [`docs/diseno/`](../../docs/diseno/README.md).

| Ruta                          | Pantalla                                                  | Feature      |
| ----------------------------- | --------------------------------------------------------- | ------------ |
| `/inicio`                     | Presentación pública (sin sesión)                         | `landing`    |
| `/login`                      | Inicio de sesión                                          | `auth`       |
| `/cambiar-contrasena`         | Cambio de la contraseña temporal (P-27)                   | `auth`       |
| `/privacidad`                 | Política de tratamiento de datos (pública)                | `legal`      |
| `/terminos`                   | Términos y condiciones de uso (pública)                   | `legal`      |
| `/`                           | Consola: Finca (resumen, capas, clima)                    | `dashboard`  |
| `/historico`                  | Histórico por variable                                    | `telemetry`  |
| `/riego`                      | Válvula, encendido manual, modo automático y riego a mano | `irrigation` |
| `/alertas`                    | Alertas                                                   | `alerts`     |
| `/nodos`                      | Nodos: estado, lote y lecturas de cada uno                | `devices`    |
| `/nodos/ficha`                | Ficha de un nodo, pieza por pieza                         | `devices`    |
| `/nodos/ph`                   | Registro manual de pH                                     | `telemetry`  |
| `/analisis`                   | Análisis del modelo de riego y su ficha                   | `analysis`   |
| `/reportes`                   | Reportes del periodo (crear y listar)                     | `reports`    |
| `/reportes/detalle`           | Detalle de un reporte, para imprimir                      | `reports`    |
| `/sistema/usuarios`           | Usuarios y sus fincas (solo administrador)                | `system`     |
| `/sistema/fincas`             | Fincas, lotes y nodos (el técnico, solo los nodos)        | `system`     |
| `/sistema/levantamiento`      | Levantamiento de la finca con el GPS                      | `survey`     |
| `/sistema/sensores`           | Salud de nodos y sensores                                 | `system`     |
| `/sistema/servicio-climatico` | Servicio climático                                        | `system`     |

Sistema es del administrador del sistema y, salvo Usuarios, también del técnico de mantenimiento
[PROVISIONAL]; quién ve cada sección lo dice `systemItemsFor` de `src/app/navigation.js` y la
API niega el resto (`403`). Una ruta que no existe muestra la página «No encontrada»; `/sistema`
lleva a la primera sección que el usuario puede usar (Usuarios o, para el técnico, Fincas y
nodos).

Las rutas dicen lo mismo que el menú y **no llevan identificadores**: el nodo o el reporte que se
abre viaja en el estado de la navegación (`nodeDetailLink` y `reportDetailLink` de
`src/app/routes.js`), que el navegador conserva al recargar. Las direcciones viejas (`/finca`,
`/finca/ph`, `/finca/nodos/:nodeId`, `/reportes/:reportId`, `/sistema/clima`) llevan a las nuevas
y quitan el identificador.

## Organización

```
src/
├── app/           # arranque: proveedores, rutas, layout general
├── features/      # UNA carpeta por dominio: dashboard, telemetry, irrigation, alerts, devices…
│   └── <dominio>/
│       ├── api.js           # hooks de datos (TanStack Query) contra la API
│       ├── components/      # componentes propios del dominio
│       └── <Algo>Page.jsx   # páginas del dominio
├── components/ui/ # componentes genéricos reutilizables (botón, tarjeta, tabla…)
├── lib/           # utilidades sin React: cliente HTTP, simulador, sesión, formatos, variables
├── hooks/         # hooks genéricos y consultas que usan varias features (nodos, alertas…)
└── styles/        # tokens de la guía visual (tokens.css) y estilos globales
```

**Reglas:**

- Una feature no importa archivos internos de otra; lo compartido sube a `components/ui` o `lib`.
- Toda llamada a la API pasa por `lib/api/client.js` y se envuelve en un hook de `api.js`.
- Importa con el alias `@/` (`import { apiFetch } from '@/lib/api/client'`).
- Gráficas con Recharts; datos del servidor con TanStack Query (nada de `fetch` suelto en componentes).
- Íconos con `lucide-react` a través de `components/ui/Icon.jsx` (por nombre, no importando
  lucide en cada pantalla); animaciones con `motion/react`; avisos con `toast` de `sonner`.
  Ver el [ADR 0004](../../docs/arquitectura/decisiones/0004-bibliotecas-interfaz-web.md).
- Las pantallas, salvo el panel y el inicio de sesión, se cargan diferidas en `app/App.jsx`
  (también la presentación, que no necesita quien ya tiene sesión) para que ningún archivo
  del paquete inicial pase de 500 kB (lo comprueba `vite.config.js`).
- Colores solo con los tokens de `styles/tokens.css` (salen de
  [`docs/marca/guia-visual.md`](../../docs/marca/guia-visual.md)); el modo oscuro cambia ahí,
  bajo `:root[data-theme='dark']`. El modo lo manejan `lib/theme.js` y `hooks/useTheme.js`
  (y un guion en `index.html` para que no parpadee al cargar); nada lee
  `prefers-color-scheme` por su cuenta.
- Solo se muestran las variables de `lib/variables.js`, que son las que el sistema mide.
- Ningún estado se comunica solo con color: siempre con texto (y, si cabe, ícono).
- Un botón dice lo que hace con texto, no solo con un ícono («Editar», «Borrar», «Conectar»,
  «Salir»): quienes usan la plataforma son agricultores y en las pruebas del 24/11 los íconos
  solos no se entendieron. Solo quedan con ícono los controles de siempre del mapa (acercar,
  alejar, norte, pantalla completa), con su nombre al pasar el mouse. Los botones miden al
  menos 44 px de alto (`button--sm`); 48 px los normales.
- Los textos legales viven en `features/legal/` (`privacyPolicy.js`, `termsOfUse.js`); el
  responsable, las rutas y la versión, en `lib/legal.js`. Si la web empieza a tratar un dato
  nuevo (o lo envía a un servicio externo), se agrega a la política y se sube `LEGAL_VERSION`.
- Si la API responde 401 a una petición con token, `lib/api/client.js` borra la sesión y
  `RequireSession` lleva al inicio de sesión; al entrar se vacía la caché de la cuenta anterior.
- `security-headers.conf` (CSP y demás cabeceras de nginx) permite el guion en línea de
  `index.html` por su hash: si se edita ese guion, `security-headers.test.js` dice el hash nuevo.
- El logo de `components/ui/Logo.jsx` es provisional hasta la votación del equipo.
- Imágenes de terceros: la foto de la portada (`assets/landing/aguacates-rama-*.webp`) es de
  [René Cadenas en Unsplash](https://unsplash.com/photos/GwFZF1ePuT8), con la
  [licencia de Unsplash](https://unsplash.com/license) (uso libre, sin pedir permiso). Se
  sirve desde el repositorio, en WebP de 900 y 1920 px, para no abrir otro origen en la CSP.
- Tamaños: celular < 768 px (barra inferior), tableta 768–1199 px (pestañas con ícono;
  la consola se apila) y escritorio ≥ 1200 px (la consola cabe en la pantalla desde
  720 px de alto). Revise los tres y el modo oscuro antes de un PR.
