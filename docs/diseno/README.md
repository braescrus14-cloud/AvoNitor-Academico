# Diseño de la aplicación web

Cómo se ve y cómo se usa la aplicación web de AvoNitor, y qué datos le pide a la API: es el
acuerdo entre frontend y backend.

| Documento | Para quién | Contenido |
|---|---|---|
| [`pantallas.md`](pantallas.md) | Frontend, coordinación | Maqueta de cada pantalla en celular, datos que muestra, acciones y estados |
| [`consola.md`](consola.md) | Frontend, coordinación | Distribución de la consola: mapa 3D, panel lateral, línea de tiempo y pestañas |
| [`datos-api.md`](datos-api.md) | Backend, frontend | Endpoints y respuestas JSON que necesita cada pantalla, con el origen de cada campo |

La identidad visual sale de [`docs/marca/guia-visual.md`](../marca/guia-visual.md)
(paleta, tipografía, botones, estados y modo oscuro). La aplicación vive en
`apps/web` y también funciona sin backend con datos simulados (ver
[`apps/web/README.md`](../../apps/web/README.md)).

> **Estado:** los endpoints de [`datos-api.md`](datos-api.md) están implementados en
> `services/api`. Un cambio de pantalla o de endpoint actualiza estos archivos en el mismo PR.

## Lenguaje visual

La maqueta usa la paleta de la guía visual con estos agregados, que la coordinación debe
aprobar para llevarlos a `docs/marca/guia-visual.md`:

- **Surcos:** líneas diagonales muy suaves en el fondo y curvas en los encabezados verde
  noche, como las filas del cultivo.
- **Esquina de hoja:** las superficies principales tienen tres esquinas redondeadas y una
  casi recta (`--radius-leaf`).
- **Un color por variable:** suelo (verde), temperatura (tierra), humedad (turquesa),
  luz (sol) y pH (violeta), siempre con su nombre y unidad al lado.
- **Tipografía:** Inter en toda la interfaz y Bricolage Grotesque solo en títulos y cifras
  grandes.
- **Movimiento con propósito:** las cifras se deslizan a su nuevo valor, la válvula
  abierta muestra agua y cuenta regresiva y cada acción se confirma con un aviso. Con
  `prefers-reduced-motion` las animaciones se apagan.
- **Consola y mapa 3D:** el único lugar con luz y sombras es el mapa de la finca, con
  colores de los tokens `--scene-*`. Es un desvío de la guía plana que debe aprobar la
  coordinación ([ADR 0006](../arquitectura/decisiones/0006-consola-3d-web.md)).
- **En vivo:** lo que se monitorea se actualiza solo cada 5 s
  ([ADR 0005](../arquitectura/decisiones/0005-actualizacion-en-vivo-web.md)). El
  indicador «En vivo» late con cada dato nuevo y dice hace cuánto llegó; cada nodo muestra
  una minigráfica de sus últimas lecturas con la tendencia escrita («+0,4 % en 1 min»); el
  croquis emite una onda por lectura; las alertas nuevas llegan como aviso y se marcan
  «Recién llegada»; las horas se escriben relativas («hace 5 s»). Si se corta la conexión,
  el indicador pasa a «Sin conexión · reintentando» con texto, no solo color.

## Principios

1. **Primero el celular.** El agricultor usa la aplicación en el campo, con una mano, con
   sol y con señal débil. Se diseña a 360 px de ancho y se amplía a escritorio, no al revés.
2. **Solo datos que el sistema mide.** Cada cifra en pantalla sale de un sensor del nodo
   (`contracts/schemas/telemetry.v2.json`), del estado del nodo
   (`node-status.v1.json`), del clima (Open-Meteo), del modelo de riego o de un registro
   manual. La tabla de [variables](#variables-que-se-muestran) es la lista cerrada.
3. **Estado con texto, no solo color.** Toda señal (en línea, válvula abierta, severidad,
   riego recomendado) lleva palabra e ícono además del color, como pide la guía visual.
4. **Una acción principal por pantalla.** El botón importante es grande (mínimo 48 px de
   alto) y está al alcance del pulgar.
5. **Acciones peligrosas con confirmación.** Encender la válvula pide duración y muestra
   cuándo se apagará sola; nunca hay riego sin `duration_s`.
6. **La web no decide.** Si un nodo está en línea, si hay que regar o qué tan grave es una
   alerta lo calcula `packages/core`; la web solo lo pinta.

## Tipos de usuario

| Usuario | `role` | Qué hace en la plataforma |
|---|---|---|
| Administrador agrícola | `farmer` | Supervisa el cultivo: estado actual, gráficos y estadísticas, análisis del modelo, reportes, riego, alertas, finca y pH |
| Administrador del sistema | `admin` | Todo lo anterior y además la sección **Sistema**: usuarios, fincas y nodos, levantamiento de la finca, salud de los sensores y del servicio climático y, cuando exista su pantalla, los parámetros de riego de cada nodo (CU-15) |
| Técnico de mantenimiento [PROVISIONAL] | `technician` | Lo del administrador agrícola en todas las fincas y, de **Sistema**, fincas y nodos (solo registrar y editar nodos), conectar nodo, levantamiento, sensores y servicio climático. No ve Usuarios ni cambia fincas, lotes, bombas, reglas de alerta ni los parámetros de riego |

Los sensores y el modelo de IA también participan, pero no usan la interfaz: sus
resultados se ven en el panel, el histórico, el análisis y el monitoreo de sensores.

## Casos de uso en la interfaz

Los casos de uso son los de [`requisitos.md`](../requisitos.md#6-casos-de-uso) (CU-01 a CU-18).
«Ambos» es el administrador agrícola (`farmer`) y el del sistema (`admin`).

| Caso de uso | Usuario | Pantalla que lo cubre |
|---|---|---|
| CU-01 Iniciar sesión | Ambos | `/login` |
| CU-02 Consultar estado del cultivo | Ambos | Panel (consola «Finca», `/`) |
| CU-03 Ver gráficos y estadísticas | Ambos | Histórico (gráfica con promedio, mínimo y máximo) |
| CU-04 Capturar y transmitir lecturas | Nodo (sin interfaz) | Sus lecturas se ven en Panel e Histórico; su salud, en Sistema › Sensores |
| CU-05 Obtener clima | Open-Meteo (sin interfaz) | Clima del día en el Panel; salud del servicio en Sistema › Servicio climático |
| CU-06 Clasificar necesidad de riego | Modelo (automático) | Análisis (historial con las entradas del modelo y «Analizar ahora»); resumen en Panel y Riego |
| CU-07 Generar alertas | Ambos (la reciben) | Alertas, aviso del Panel y contador en la navegación |
| CU-08 Activar y desactivar riego | Nodo, en modo automático | Riego (estado de la bomba e historial) |
| CU-09 Gestionar usuarios | Admin. del sistema | Sistema › Usuarios |
| CU-10 Generar reportes | Ambos | Reportes y detalle imprimible (PDF desde el navegador) |
| CU-11 Cerrar sesión | Ambos | Menú de la cuenta (escritorio) o menú completo del avatar (celular) |
| Guía de primer uso (sin CU) | Ambos | Sale sola la primera vez; después, **Ver la guía** en el menú de la cuenta ([pantallas §1.2](pantallas.md#12-guía-de-primer-uso)) |
| CU-12 Registrar consumo de agua | Nodo y core (sin interfaz) | Riego (litros de hoy, por riego y por bomba) y Reportes; sin caudalímetro el core estima los litros con el caudal nominal del nodo |
| CU-13 Regar a mano y cambiar el modo | Ambos | Riego |
| CU-14 Cortar el riego por seguridad | Nodo y core | Riego (historial, con el motivo de fin `end_reason`) y Alertas |
| CU-15 Configurar umbrales | Admin. del sistema | **Sin pantalla todavía** (ver abajo) |
| CU-16 Registrar pH | Ambos | Registro de pH (`/nodos/ph`) |
| CU-17 Gestionar nodos | Ambos consultan; el admin registra | Nodos y finca (consulta); alta y edición en Sistema › Fincas y nodos |
| CU-18 Exportar datasets | Ambos | Histórico (Datos › Descargar CSV, `GET /datasets/irrigation`) |

### Pantallas que faltan

Cómo deberían verse para que las use cualquier persona, no solo quien conoce el sistema.
No están implementadas.

- **CU-15 Configurar umbrales** (Sistema › Riego, solo `admin`). Un formulario por nodo con
  cuatro campos: «Humedad del suelo para empezar a regar (%)», «Tiempo máximo de cada riego
  (min)», «Cada cuánto lee el nodo (s)» y «Caudal de la bomba (L/min)». Cada campo dice su
  unidad, su rango permitido y el valor actual, y explica en una línea para qué sirve. El
  formulario no deja guardar un valor fuera de rango y dice cuál es el rango; la API lo
  vuelve a validar. Antes de guardar muestra qué cambia («de 45 % a 40 %») y, al guardar,
  quién y cuándo hizo el último ajuste. El caudal se puede dejar vacío («sin medir») y la
  pantalla explica cómo medirlo con un balde y un cronómetro. No muestra ni pide claves,
  contraseñas ni datos del Wi-Fi o del broker: eso se configura en el portal del nodo. Datos:
  `PATCH /irrigation/nodes/{node_id}/settings` ([`datos-api.md`](datos-api.md)).

## Navegación

```mermaid
flowchart LR
  inicio[Presentación] --> login[Inicio de sesión]
  login --> panel[Panel]
  panel --> historico[Histórico]
  panel --> analisis[Análisis]
  panel --> reportes[Reportes]
  reportes --> reporte[Detalle de reporte]
  panel --> riego[Riego]
  panel --> alertas[Alertas]
  panel --> finca[Nodos y finca]
  finca --> ph[Registro de pH]
  panel -. admin y técnico .-> sistema[Sistema: usuarios, fincas, levantamiento, sensores, clima]
```

La navegación se agrupa en **Supervisión** (Panel, Histórico, Análisis, Reportes),
**Operación** (Riego, Alertas), **Finca** (Nodos y finca, pH) y **Sistema** (admin; el técnico,
todo salvo Usuarios).

Desde el [ADR 0006](../arquitectura/decisiones/0006-consola-3d-web.md) la vista general
(«Finca», `/`) es una consola con mapa 3D y línea de tiempo ([`consola.md`](consola.md));
las demás pantallas son páginas completas con espacio para trabajar.

- **No hay menú «Más»:** cada destino está a la vista o a un toque.
- **Celular (< 768 px):** barra inferior con las cinco pestañas principales, en el orden
  de escritorio (Finca, Nodos, Riego, Alertas, Análisis). El avatar de la barra superior
  abre el **menú completo**: el usuario con su rol y la salida, la finca que ve, el modo
  claro u oscuro y todos los destinos agrupados por sección. La barra superior muestra
  además el estado en vivo y las alertas nuevas.
- **Tableta y escritorio (≥ 768 px):** barra superior con todas las pestañas (Finca,
  Nodos, Riego, Alertas, Análisis, Histórico, Reportes y, para el administrador y el técnico,
  Sistema; solo ícono por debajo de 1440 px), sus contadores, el botón de la finca que se ve
  (también en celular) y el menú de la cuenta. El pH se registra desde
  Nodos («Registrar pH»). Sistema tiene subpestañas: Usuarios, Fincas y nodos, Levantamiento,
  Sensores y Servicio climático.
- Todas las rutas, salvo `/inicio` (presentación) y `/login`, exigen sesión. Sin sesión,
  la raíz lleva a la presentación y el resto al inicio de sesión. Las de **Sistema**
  muestran un aviso si entra un administrador agrícola, y Usuarios si entra un técnico (la API
  además responde `403`).

| Pantalla | Ruta | Feature (`apps/web/src/features/`) | Dominio del core |
|---|---|---|---|
| Presentación | `/inicio` | `landing` | — |
| Inicio de sesión | `/login` | `auth` | `auth` |
| Panel principal | `/` | `dashboard` | `devices`, `weather`, `irrigation`, `alerts` |
| Histórico | `/historico` | `telemetry` | `telemetry` |
| Análisis | `/analisis` | `analysis` | `irrigation` |
| Reportes | `/reportes`, `/reportes/detalle` | `reports` | `reports` |
| Riego | `/riego` | `irrigation` | `irrigation` |
| Alertas | `/alertas` | `alerts` | `alerts` |
| Nodos y finca | `/nodos` | `devices` | `devices`, `farms` |
| Registro de pH | `/nodos/ph` | `telemetry` | `telemetry` |
| Sistema › Usuarios | `/sistema/usuarios` | `system` | `auth` |
| Sistema › Fincas y nodos | `/sistema/fincas` | `system` | `farms`, `devices` |
| Sistema › Levantamiento | `/sistema/levantamiento` | `survey` | `farms` |
| Sistema › Sensores | `/sistema/sensores` | `system` | `devices` |
| Sistema › Servicio climático | `/sistema/servicio-climatico` | `system` | `weather` |

## Variables que se muestran

| Variable | Campo | Unidad | Fuente | Pantallas |
|---|---|---|---|---|
| Humedad del suelo | `soil_moisture_pct` | % | Sonda resistiva YL-100 (GPIO34) | Panel, Histórico, Finca |
| Temperatura del aire | `air_temperature_c` | °C | DHT22 | Panel, Histórico |
| Humedad ambiental | `air_humidity_pct` | % HR | DHT22 | Panel, Histórico |
| Luz | `light_detected`¹ | sí/no (Iluminado / Oscuro) | Módulo LDR, salida digital DO (GPIO16) | Panel, Histórico |
| pH del suelo | `soil_ph` | pH | Registro manual del agricultor | Histórico, Registro de pH |
| Lluvia de las últimas 24 h | `precipitation_mm` | mm | Open-Meteo (observada, no prevista) | Panel, Análisis |
| Probabilidad de lluvia (próximas 12 h) | `precipitation_probability_pct` | % | Open-Meteo (pronóstico) | Panel, Análisis |
| En línea / desconectado | `online` | — | `node-status.v1` (LWT del broker) | Panel, Finca |
| Válvula abierta | `valve_open` | — | `node-status.v1` | Panel, Riego |
| Señal Wi-Fi | `rssi_dbm` | dBm | `telemetry.v2` | Finca |
| Versión de firmware | `firmware_version` | — | `node-status.v1` | Finca |
| Riego recomendado | `irrigation_recommended` | sí/no | Modelo de `ml/configs/irrigation.yaml` | Panel, Riego, Análisis |
| Agua aplicada | `water_volume_l`, `water_today_l` | L | Estimada por el core con el caudal nominal del nodo (`water_volume_source`); el caudalímetro está previsto | Riego, Reportes |
| Lecturas recibidas y pérdida | `readings_last_hour`, `packet_loss_pct` | —, % | Conteo de `seq` en `telemetry.v2` | Sistema › Sensores |

¹ El módulo LDR solo dice si hay luz o no (umbral fijado con su potenciómetro): se muestra como
«Iluminado» u «Oscuro», nunca como un número, en lux ni en nivel. Campo `light_detected` de
`telemetry.v2`. Donde se agregan lecturas (histórico, reportes, entradas del modelo) la API da
la fracción de lecturas con luz (0-1) y la web la muestra como «% con luz».

**Fuera de alcance por ahora** (no se muestran aunque la marca use sus íconos):
plagas, enfermedades, producción, evapotranspiración, viento y temperatura del
pronóstico. Se agregarán cuando exista el dominio y el sensor o la fuente que los mida.

## Estados comunes de cada pantalla

| Estado | Qué ve el usuario |
|---|---|
| Cargando | Texto “Cargando…” en el lugar del contenido; la estructura de la pantalla no salta |
| Error | Mensaje que dice qué falló y botón “Reintentar” |
| Falla de la pantalla | Si la pantalla misma falla al pintarse, «Esta pantalla tuvo un problema» con “Reintentar” en su lugar; el menú sigue y basta con ir a otra sección (`ScreenErrorBoundary`). Si no se pudo descargar su código porque se publicó una versión nueva, «Hay una versión nueva de AvoNitor» con “Recargar” |
| Vacío | Frase que explica por qué no hay datos y qué hacer (p. ej. “Aún no hay riegos registrados”) |
| Dato viejo | Si la última lectura tiene más de 5 min (RF-08), se muestra la hora en ámbar con “Lectura antigua” (el umbral lo define el core en `stale`) |
| Sin conexión | El indicador «En vivo» cambia a «Sin conexión · reintentando» y los datos que ya estaban se quedan en pantalla |

## Cómo revisar esta propuesta

1. Lee [`pantallas.md`](pantallas.md) y abre la maqueta en el celular
   (`npm run dev -- --host` en `apps/web` con `VITE_USE_MOCKS=true`).
2. Backend: confirma o corrige cada endpoint de [`datos-api.md`](datos-api.md); cualquier
   cambio se hace en ese archivo y en los datos simulados en el mismo PR.
3. Coordinación: aprueba el PR; a partir de ahí los endpoints quedan como acuerdo.
