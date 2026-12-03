# Pantallas

Maquetas a 360 px de ancho (celular). En escritorio las tarjetas se reparten en dos o
tres columnas y la barra inferior pasa a ser una barra lateral. Los nombres entre
`backticks` son los campos de [`datos-api.md`](datos-api.md).

> Desde el [ADR 0006](../arquitectura/decisiones/0006-consola-3d-web.md) el panel
> principal (sección 2) es la consola de la finca, con mapa 3D y línea de tiempo
> ([`consola.md`](consola.md)). El resto de pantallas siguen estas maquetas y suman, donde
> ayuda, una sección de gráficas en vivo (`TrendCard`).

**Sección de gráficas en vivo** (ficha del nodo, Riego y Análisis; Nodos tiene su propia
comparación, sección 6). Arriba, el título,
qué se está mirando y la ventana: 1 h, 6 h, 24 h o 7 días (abre en 6 h [PROVISIONAL]). Hasta
6 h la API da puntos de 5 min, así que la última hora se ve con detalle. Cada variable es un
panel propio a todo el ancho: cómo leerla, la gráfica grande (eje Y con cinco marcas, eje de
tiempo según la ventana, una línea por nodo cortada donde no hubo lecturas y el último punto
latiendo) y debajo una tarjeta por nodo con el valor, cuánto cambió en la ventana y su mínimo,
promedio y máximo. Al pasar el puntero, el dedo o las flechas por una gráfica, una línea
vertical con la lectura de cada nodo se mueve a esa hora en todas; las tarjetas muestran esa
hora.

Colores y componentes según [`guia-visual.md`](../marca/guia-visual.md): fondo `mint-50`,
tarjetas blancas con borde `line-200` y radio 12 px, acciones primarias en `forest-900`,
foco de teclado `teal-700` de 2 px.

---

## 0. Presentación — `/inicio`

**Objetivo:** contar qué es AvoNitor a quien abre el sitio sin sesión, mostrarle el
producto real funcionando, dejarle probar la consola y llevarlo a entrar.

```
┌────────────────────────────────┐
│ [logo AvoNitor] [☀][Ingresar →]│  ← barra fija; anclas desde 900 px; borde al bajar;
│                                │    ☀/☾ cambia el modo claro u oscuro
│┌──────────────────────────────┐│
││ 🍃 MONITOREO INTELIGENTE DE  ││  ← portada: foto de aguacates en la rama bajo
││    AGUACATE                  ││    un velo grafito (a la izquierda en
││ AvoNitor                     ││    escritorio); igual en claro y oscuro
││ Cada lote de su aguacatal,   ││
││ medido en vivo y regado a    ││
││ tiempo.                      ││
││ [Ingresar a la plataforma →] ││  ← botón amarillo cultivo
││ [▶ Probar la consola]        ││
││ Monitoreo · IA · Riego       ││
││ ┌ 🌡 Temperatura  19,4 °C ┐  ││  ← lecturas en vivo del Nodo 01 de la finca
││ ┌ 💧 Humedad suelo 38,4 % ┐  ││    de demostración, en vidrio; a la derecha
││ ┌ 💧 Humedad aire  68,8 % ┐  ││    en escritorio
│└──────────────────────────────┘│
│ [Monitoreo] [IA] [Clima]      │  ← cuatro tarjetas de lo que hace, cada una
│ [Riego automático]            │    con su color (1, 2 o 4 columnas)
│ ┌──────────────────────────────┐ │
│ │ ● ● ● avonitor · Centro de  │ │  ← VIDEO del producto real; arranca solo y
│ │ control   Producto real ·   │ │    sin sonido
│ │ ▶ [video 16:9]              │ │
│ │ ▶ ━━━━●━━━━━━  0:42 / 1:10 ⛶│ │  ← pausa, avance, pantalla completa
│ │ [0:00 La finca en 3D] [0:12…│ │  ← capítulos
│ └──────────────────────────────┘ │
│ 5 s · 5 variables · 24 h · 7   │  ← cifras salidas de constantes del código
│ días · 3 protecciones          │
│ PRUÉBELA USTED                 │
│ ┌ Centro de control (demo) ──┐ │  ← consola de demostración (Timeline,
│ │ dibujo · línea de tiempo …  │ │    TimeChart, EventLog, panel lateral)
│ └────────────────────────────┘ │
│ CÓMO FUNCIONA (fija al bajar)  │
│ 01 Mide ─ 02 Analiza ─ …       │  ← el desplazamiento lleva un pulso del nodo
│ [diagrama: nodo → nube → válvula → celular]  a la nube, la válvula y el celular
│ QUÉ MIDE                       │
│ ┌ carta grande ──────┐ ┌mini┐  │  ← baraja: la variable en grande en el nodo
│ │ [Nodo 01|Nodo 02]   │ │mini│  │    elegido: dato en vivo; mín., prom. y máx.;
│ │ 38,4 %  mín·prom·máx│ │mini│  │    una columna por hora (pH: un punto por
│ │ ▁▂▃▅▇ columnas 24 h │ │mini│  │    registro del mes) y rango del sensor;
│ │ rango del sensor    │ │    │  │    miniaturas apiladas a la derecha
│ └─────────────────────┘ └────┘ │
│ PÁGINAS DE TRABAJO             │  ← misma baraja, empezando por la consola:
│ (captura + «En vivo» + lista)  │    captura real, muestra en vivo y qué se hace
│ RIEGO SEGURO                   │
│ [Arranca cerrada] [Tiempo máx.]│  ← cada salvaguarda se demuestra en una
│ [Sin conexión]   [banco]       │    banco de prueba: nodo, válvula, agua, aguacate
│ Hoy, el riego · Plagas,        │
│ Bacterias, Enfermedades        │
│ (Próximamente) [Ingresar →]    │
└────────────────────────────────┘
```

| Datos | Acciones | Estados |
|---|---|---|
| Del **simulador** (`lib/api/mockServer.js`), nunca de la API real: `/devices`, `/telemetry/recent`, `/telemetry/history`, `/irrigation/commands`, `/alerts`, `/analysis/runs`, `/irrigation/recommendations/latest`. El video, las capturas de las páginas y la foto de la portada (de Unsplash, crédito en `apps/web/README.md`) son archivos de `assets/landing/` | Ingresar → `/login`; con sesión, «Ir a mi finca» → `/`; reproducir, pausar o saltar a un capítulo del video; reproducir, arrastrar la línea de tiempo, tocar una gráfica o un evento; elegir una carta de las barajas; elegir una salvaguarda | Video reproduciendo / en pausa (fuera de pantalla se pausa solo); consola en vivo / repasando (insignia «Repasando · fecha»); barajas pasando solas / en pausa; banco de prueba cargando (aro de respaldo); con o sin sesión (cambia el botón) |

- **Video del producto.** `assets/landing/avonitor-demo.mp4` (y `.webm`) es la consola real
  grabada con la finca simulada recorriendo un caso de uso: la finca en 3D, los nodos y
  la ficha de uno, una alerta, el análisis del modelo, un riego con su cuenta regresiva, el
  histórico y un reporte.
  Se compone con HyperFrames; las fuentes y cómo volver a generarlo están en
  [`docs/marca/video-landing/`](../marca/video-landing/README.md). Los capítulos van en
  `VIDEO_CHAPTERS` (`features/landing/content.js`). No tiene audio: arranca solo y sin
  sonido; con `prefers-reduced-motion` espera a que lo reproduzcan.
- **Cómo funciona.** El diagrama es una maqueta isométrica: el bloque de tierra con el
  nodo, la electroválvula, el router con el servidor del modelo y el celular. Se genera
  con el kit de `/anatomy`
  ([`docs/marca/figuras/recorrido-dato/`](../marca/figuras/recorrido-dato/README.md)).
  La sección no se queda fija al bajar (antes ocupaba varias pantallas y estorbaba el
  desplazamiento, según las pruebas del 23/11). Mientras se ve, un pulso pasa de un paso al
  siguiente cada 5 s por los cables reales y, entre antenas, por el aire
  (`features/landing/flow.js`). Con «reducir movimiento» no avanza solo. Cada estación se
  enciende con el aviso que muestra la app en ese paso: LED del nodo, servidor, tierra
  mojada y notificación en el celular. Tocar un paso salta a él y detiene el recorrido. La
  maqueta se descarga aparte; mientras carga, se ve un hueco del mismo tamaño. En celular
  el diagrama queda arriba y debajo los cuatro pasos.
- **Qué mide hora por hora.** La carta grande muestra la variable en el nodo que se elija
  (la elección se mantiene al pasar de carta): el dato en vivo; el mínimo, el promedio y el
  máximo del periodo; una columna por hora de las últimas 24 h (la de la hora en curso
  resalta, el mínimo y el máximo llevan su cifra, la noche de 18:00 a 6:00 va sombreada) y,
  al pasar el puntero, la hora y la cifra de cada columna. El pH, que se anota a mano, se
  ve como un punto por registro del último mes. Las columnas nacen en cero (o en el mínimo
  del rango del sensor si es mayor), para no exagerar los cambios. Geometría en
  `features/landing/dayChart.js`.
- **Barajas.** «Qué mide» y «Páginas de trabajo» usan `ShowcaseDeck`: avanzan solas
  mientras se ven (la barra de la carta activa marca el tiempo), se detienen al pasar el
  puntero, al enfocarlas o con «Pausar», y se recorren con las flechas del teclado. Con
  `prefers-reduced-motion` no avanzan solas. Las capturas de las páginas se tomaron de la
  app con la finca simulada (`assets/landing/pages/`, 1200 × 750 en WebP, de una ventana
  de 1440 × 900) con `docs/marca/video-landing/capture-pages.mjs`; si una página cambia
  mucho, se vuelven a tomar. La primera carta es la
  consola de la finca (`console.webp`).
- **Riego seguro en un banco de prueba.** Es una figura isométrica de la estación de
  riego (`features/landing/safety/`): el nodo, la electroválvula, el manómetro, el
  flujómetro, el temporizador y el aguacate. Se genera con el kit de `/anatomy`
  ([`docs/marca/figuras/estacion-riego/`](../marca/figuras/estacion-riego/README.md)).
  Sigue el guion de `safetyTimeline.js` con el tiempo acelerado, y la pantalla avisa que
  es una simulación. Los LED, la bobina, las agujas, las paletas y las gotas cuentan cada
  salvaguarda. Se descarga aparte, cuando la sección está por verse; mientras carga se ve
  el aro del temporizador. Fuera de pantalla no se anima. Con `prefers-reduced-motion`
  muestra cada salvaguarda quieta y ya cumplida. En el celular, el estado va debajo de la
  figura.
- **Demostración con la consola real.** Quien visita no tiene sesión, así que la página
  corre el mismo simulador del modo demostración en el navegador (se descarga aparte,
  ~8 kB comprimidos) bajo la clave de caché `demo`. La pintan los componentes de la
  consola (`ConsoleView`, `Timeline`, `TimeChart`, `EventLog`, `NodeList`, `StatGrid`,
  `Metric`) y las mismas funciones (`buildActivity`, `nodeSnapshots`,
  `lib/consoleCharts.js`). Todo lo simulado lleva la insignia «Demostración · datos
  simulados» o lo dice el texto.
- El dibujo de la finca hace de mapa: la mancha de cada lote se mezcla de seco a húmedo
  con la humedad del suelo del nodo (solo para pintar), el nodo emite una onda con cada
  lectura y el agua corre por la tubería solo con una válvula abierta. En reproducción
  muestra el instante elegido.
- Quien abre la raíz (`/`) sin sesión llega aquí; un enlace a otra ruta interna (p. ej.
  `/riego`) va directo a `/login` y vuelve a esa ruta después de entrar.
- Solo cuenta lo que el sistema hace hoy; plagas, bacterias y enfermedades se dicen como
  lo que viene.
- El dibujo lleva una descripción para lectores de pantalla con el estado de cada nodo.
  Con `prefers-reduced-motion` no se mueve.
- El inicio de sesión tiene un enlace «Conocer AvoNitor» de vuelta a esta página.

---

## 1. Inicio de sesión — `/login`

**Objetivo:** entrar con la cuenta asignada por la coordinación.

```
┌────────────────────────────────┐
│                                │
│        [ícono]  AvoNitor       │
│  Monitoreo inteligente de      │
│  cultivos                      │
│                                │
│  Correo electrónico            │
│  ┌──────────────────────────┐  │
│  │ agricultor@finca.co      │  │
│  └──────────────────────────┘  │
│  Contraseña                    │
│  ┌──────────────────────────┐  │
│  │ ••••••••            [ver] │  │
│  └──────────────────────────┘  │
│                                │
│  ┌──────────────────────────┐  │
│  │        Ingresar          │  │  ← primario, 48 px
│  └──────────────────────────┘  │
│  ⚠ Correo o contraseña         │  ← solo si falla
│    incorrectos                 │
└────────────────────────────────┘
```

| Datos | Acciones | Estados |
|---|---|---|
| `email`, `password` (entrada) | Ingresar → `POST /auth/login`; ir a `/` | Enviando (botón deshabilitado, “Ingresando…”), credenciales inválidas (401), sin conexión |

- Sin registro público ni “olvidé mi contraseña” en esta versión: los usuarios los crea la
  coordinación.
- Teclado de correo (`type="email"`) y `autocomplete` para que el celular recuerde la cuenta.
- Después de entrar vuelve a la ruta que la persona intentaba abrir (por ejemplo, un enlace a
  `/riego`), no siempre a `/`.

### 1.1. Cambio de contraseña — `/cambiar-contrasena`

**Objetivo:** que quien recibió una contraseña temporal del administrador (P-27) cree la suya
antes de usar la aplicación.

| Datos | Acciones | Estados |
|---|---|---|
| Contraseña temporal, nueva y su repetición (entrada); `password_change_required` de `POST /auth/login` | Guardar y continuar → `POST /auth/password` y volver a la ruta que pedía; «Salir sin cambiarla» cierra la sesión | Guardando (botón deshabilitado), contraseñas que no coinciden, nueva corta o igual a la actual (se avisa antes de enviar), temporal incorrecta (400, con el mensaje de la API), demasiados intentos (429), sin conexión |

- Mientras la sesión pida el cambio, cualquier otra ruta interna lleva aquí (`RequireSession`):
  con ese token la API responde 403 en todo lo demás.
- Mismo diseño del inicio de sesión. Los tres campos tienen el botón para ver la contraseña y
  `autocomplete="new-password"` en la nueva, para que el celular ofrezca guardarla.

### 1.2. Guía de primer uso

**Objetivo:** que un agricultor que nunca usó la plataforma sepa en un minuto para qué
sirve cada parte. La pidieron en las pruebas del 24/11.

- Sale sola la primera vez que **cada persona** entra en ese navegador (en un computador
  compartido de la finca, cada una la ve). Se abre sobre la pantalla en la que se entra.
- Una tarjeta por paso: «Paso N de M», un ícono grande, un título y dos o tres frases
  sencillas. Botones de 56 px con texto: **Atrás**, **Siguiente** y, al final, **Empezar**;
  **Saltar la guía** en todos los pasos menos el último; Escape también la cierra.
- **Agricultor** (6 pasos): bienvenida, Finca (el mapa y los colores: verde normal,
  amarillo revisar, rojo atender), Riego (regar con un botón o en automático; la válvula
  se cierra sola), Alertas (la campana y su número), Nodos (qué es un nodo y qué revisar si
  sale «Sin conexión») y cómo volver a verla.
- **Administrador** (8 pasos): lo mismo más Sistema (crear fincas con «Agregar finca» y
  asignarlas) y Levantamiento (dibujar el terreno tocando el plano o con el GPS).
- Terminarla o saltarla la marca como vista en el navegador (`features/guide/seen.js`,
  por usuario y por versión de la guía). **Ver la guía** en el menú de la cuenta (y en el
  menú del celular) la abre otra vez.
- En el celular la tarjeta queda abajo, al alcance del pulgar; desde 640 px, centrada.

---

## 2. Panel principal — `/`

**Objetivo:** en 5 segundos saber si el cultivo está bien, si hay que regar y si algo
falló.

**Una finca a la vez.** Todas las pantallas muestran la finca que se ve: sus nodos, alertas,
riegos, recomendaciones y clima (la web manda `farm_id` en cada consulta). Quien ve más de
una (el administrador, o un agricultor con varias asignadas) la cambia con el botón de la
finca, a la izquierda de la barra superior y visible en todos los tamaños; el navegador la
recuerda. Sin elegir, se ve la primera. Para el administrador ese menú trae además
«Agregar finca» (abre el alta en Sistema › Fincas y nodos) y «Asignar fincas a
agricultores» (Usuarios). Al crear una finca, la misma tarjeta pregunta qué agricultores la
verán y permite pasar a verla. Sistema › Fincas y nodos es la excepción: lista todas.

```
┌────────────────────────────────┐
│ [ícono] AvoNitor     Finca UTS │
├────────────────────────────────┤
│ ┌ ⚠ 2 alertas activas ─────── ›┐│  ← solo si hay; ámbar o rojo según la más grave
│ └──────────────────────────────┘│
│ ┌ Recomendación de riego ─────┐ │
│ │ 💧 Riego recomendado        │ │  ← o “Sin riego recomendado” con otro ícono
│ │ Nodo 01 · hace 12 min       │ │
│ │ [ Ir a riego ]              │ │
│ └─────────────────────────────┘ │
│ ┌ Clima de hoy ───────────────┐ │
│ │ Llovió (24 h)     4.2 mm    │ │
│ │ Prob. lluvia 12 h 65 %      │ │
│ │ Fuente: Open-Meteo          │ │
│ └─────────────────────────────┘ │
│ Nodos                           │
│ ┌ Nodo 01 · Lote norte ───────┐ │
│ │ ● En línea   Válvula cerrada│ │
│ │ ┌─────────┐ ┌─────────┐     │ │
│ │ │Suelo    │ │Temp.    │     │ │
│ │ │ 38.5 %  │ │ 24.1 °C │     │ │
│ │ └─────────┘ └─────────┘     │ │
│ │ ┌─────────┐ ┌─────────┐     │ │
│ │ │Hum. aire│ │Luz      │     │ │
│ │ │ 71 %    │ │Iluminado│     │ │
│ │ └─────────┘ └─────────┘     │ │
│ │ Última lectura 9:30 a. m.   │ │
│ └─────────────────────────────┘ │
│ ┌ Nodo 02 · Lote sur ─────────┐ │
│ │ ○ Desconectado desde 7:02   │ │  ← lecturas en gris, con la hora
│ └─────────────────────────────┘ │
├────────────────────────────────┤
│ Panel  Histórico Riego Alertas Finca │  ← barra inferior
└────────────────────────────────┘
```

La luz se muestra como «Iluminado» u «Oscuro» (campo `light_detected` de `telemetry.v2`): el
módulo LDR solo dice si hay luz o no, así que no hay número, lux ni nivel.

| Bloque | Datos | Endpoint |
|---|---|---|
| Aviso de alertas | Cantidad de alertas `new` y la severidad más alta | `GET /alerts?status=new` |
| Recomendación | `irrigation_recommended`, `node_id`, `created_at` | `GET /irrigation/recommendations/latest` |
| Clima del día | `precipitation_mm`, `precipitation_probability_pct`, `fetched_at` | `GET /weather/today` |
| Tarjeta de nodo | `name`, `lot`, `online`, `valve_open`, `latest_reading.*`, `stale` | `GET /devices` |

- En la consola, la pestaña «Resumen» abre con **Estado**: la finca y su municipio y tres
  tarjetas que responden el objetivo de esta pantalla, cada una con tono, ícono, una frase y
  el enlace a donde se actúa (`lib/farmStatus.js`, solo resume lo que ya decide la API):
  - **Atención** (→ Alertas): cuántas alertas nuevas hay, con el tono y el título de la más
    grave; verde si no hay.
  - **Riego** (→ Riego): lo que se está regando; si no, el nodo que el modelo recomienda
    regar (ámbar), «No hace falta regar» o «Sin recomendación», con el agua de la ventana.
  - **Conexión** (→ Nodos): nodos en línea y cuáles no; ámbar si falta alguno, rojo si
    ninguno manda datos.
- Las cuatro variables usan siempre el mismo orden, ícono y unidad en toda la aplicación.
- Se refresca solo cada 5 s (ADR 0005): reloj con segundos, indicador «En vivo», una
  minigráfica de suelo por nodo y actividad reciente (alertas, riegos y análisis).
  Tarjeta de nodo: además, `GET /telemetry/recent` para la minigráfica y la tendencia.
- «Eventos clave» y las marcas de la línea de tiempo: todas las alertas y órdenes de riego,
  pero de los análisis solo el primero de cada nodo, los que cambian la recomendación y los
  pedidos a mano (`keyRuns` en `lib/activity.js`). El análisis programado corre cada 30 min
  por nodo; la lista completa está en Análisis.
- Un nodo desconectado muestra sus últimas lecturas atenuadas y la hora de la última
  conexión, nunca valores vacíos que parezcan ceros.
- En el mapa 3D, las etiquetas de los nodos no se tapan: si dos chocan en pantalla (nodos
  cercanos o la cámara de lado), la de atrás sube un piso, hasta tres (`labelLayout.js`).
  Así siempre se leen la humedad y el número de alertas de cada nodo.
- El mapa 3D dibuja la finca con lo levantado (`GET /farms/{id}/features`,
  `lib/surveyLayout.js`): el lindero, los lotes con su contorno, las tuberías principales y
  laterales, los árboles de cada hilera (tantos como contó la API), el tanque en la fuente de
  agua, las válvulas, los sitios de nodo y las referencias. Lo que no está levantado se
  estima como antes, se avisa en la leyenda («Aproximado: árboles y tanque»; «Croquis
  aproximado: la finca aún no está levantada» solo si no hay nada levantado) y los lotes
  estimados van punteados. La
  tubería principal levantada es de toda la finca: el agua corre por ella si riega cualquier
  nodo; cada lateral va con el nodo más cercano. Un nodo registrado sin coordenadas va en el
  sitio que se le marcó (deja de ser estimado); solo sin sitio se reparte alrededor del centro.
  El administrador ve en la leyenda **Editar el terreno**, que lleva a Sistema › Levantamiento.
- Sin finca (una instalación recién hecha), el mapa dice «Aún no hay una finca para dibujar»
  en vez de quedarse cargando. En Nodos, el administrador del sistema ve que se da de alta
  en Sistema › Fincas y nodos; un agricultor, que se la pida a la coordinación. «Registrar pH» no
  aparece mientras no haya nodos.
- Una ruta interna que no existe muestra «Esta página no existe» con un enlace a la finca,
  en vez de llevar a la finca sin avisar.

---

## 3. Histórico — `/historico`

**Objetivo:** ver cómo cambiaron las variables y comparar nodos para entender el
comportamiento del cultivo.

```
┌──────────────────────────────────────────────────────────┐
│ Histórico                                                │
│ ┌ filtros, en una fila ────────────────────────────────┐ │
│ │ Periodo             Qué ver            Qué nodos (≤3)│ │
│ │ (En vivo)(24 h)(7 d) [Suelo✓][Temp✓]   [— 01✓][— 02] │ │  ← cada nodo con su color
│ │ (30 d)(Fechas)       [Aire✓][Luz✓][pH✓]               │ │
│ └──────────────────────────────────────────────────────┘ │
│ ┌ Humedad del suelo (%) ───────────────────────────────┐ │  ← una tarjeta por variable,
│ │ Nodo  Prom. Mín.  Máx.                               │ │    cada una en su fila
│ │ — 01  31,9  19,7  59,3                               │ │
│ │ — 02  31,5  19,7  54,2                               │ │
│ │  ╭─╮__/‾‾\___/‾‾‾\____  (líneas)                     │ │
│ └──────────────────────────────────────────────────────┘ │
│ ┌ Temperatura del aire (°C) ───────────────────────────┐ │
│ │ …                                                    │ │
│ └──────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

- **Filtros arriba**, en una barra y uno al lado del otro: periodo, qué variables ver (fichas;
  abren todas marcadas; toman el ancho que sobra) y qué nodos comparar (fichas, hasta 3;
  aparece si la finca tiene más de uno). Un grupo baja de línea solo cuando no cabe, como en
  el celular, donde quedan uno debajo del otro. Siempre queda
  al menos una variable y un nodo; con el tope de nodos lleno, las demás fichas se
  deshabilitan. Cada variable ocupa una fila a todo el ancho, en el orden de las fichas.
- **Con un nodo**, cada tarjeta trae promedio, mínimo y máximo en cifras grandes y la línea
  del promedio con la banda mín–máx. **Con varios**, una tabla con los tres valores por nodo y
  una línea por nodo; la tabla, con el color de cada uno, hace de leyenda.
- El primer nodo elegido es el de la consola: consola e histórico miran lo mismo.
- **Datos › Descargar CSV**, al final de la barra: el periodo del primer nodo elegido, una
  fila por hora (lecturas, clima y riego; `GET /datasets/irrigation`), para abrirlo en una
  hoja de cálculo. Debajo dice de qué nodo es; en vivo descarga las últimas 24 h. Si el
  periodo no cabe (más de 31 días), el aviso dice por qué.

| Datos | Acciones | Estados |
|---|---|---|
| `points[].ts`, `avg`, `min`, `max`, `unit`, `interval`; resumen `summary.avg/min/max` (una consulta por nodo y variable); en vivo, `readings[]` de `GET /telemetry/recent` | Elegir periodo (En vivo / 24 h / 7 d / 30 d o fechas), variables y nodos; descargar el CSV | Sin datos en el rango, rango inválido (desde > hasta) |

- Una sola variable por gráfica: en celular dos ejes Y no se leen. Por eso comparar
  variables es ver varias tarjetas, y comparar nodos es ver varias líneas en la misma.
- El nombre y la unidad van en el título de la gráfica y en el tooltip.
- El pH no está en el histórico: es manual y escaso, la API responde `422` a
  `variable=soil_ph` porque el histórico todavía no lee las lecturas manuales
  (`datos-api.md`), y su historial se ve en Registro de pH.
- La luz es sí/no: en vivo se pinta en escalones entre «Oscuro» e «Iluminado»; agrupada, como
  el % de lecturas con luz de cada intervalo (eje fijo de 0 a 100 %).
- El backend agrega los puntos (`interval` 1 h para 24 h y 7 d, 1 d para 30 d; 5 min si las
  fechas elegidas abarcan 6 h o menos) para no mandar miles de lecturas a un celular.
- «En vivo» (periodo por defecto) muestra las últimas lecturas crudas, sin agrupar, y
  avanza sola cada 5 s. No aplica al pH, que es manual. En vivo se ve solo el primer nodo
  elegido: para comparar nodos se elige un periodo, y la página lo dice.
- Sin nodos registrados lo dice («No hay nodos registrados todavía») en vez de la gráfica.
- **Huecos:** donde el nodo no mandó datos la línea se corta, en vez de unir los dos lados con
  una recta que parece un cambio real.
  - Es hueco un salto de más de tres pasos: tres grupos en las series agrupadas, o tres veces
    el paso típico de las lecturas en vivo, y nunca menos de 2 min [PROVISIONAL].
  - En una sola línea (un nodo o en vivo) el hueco se sombrea, con «Sin lecturas» si es ancho.
  - Una lectura suelta entre dos huecos lleva punto.
  - Con 60 puntos o menos, cada uno lleva el suyo, para que los tramos cortos se vean.
- **Eje de tiempo:** en rangos de más de 36 h marca cada medianoche una vez; en los cortos,
  horas.
- **Movimiento:** al cambiar el periodo o los nodos la gráfica entra subiendo. En vivo, la
  última lectura late. Las líneas no se dibujan con animación de trazo, que queda a medias si
  el navegador frena la página. Con «reducir movimiento» no hay latido.

---

## 4. Riego — `/riego`

**Objetivo:** ver si la válvula está abierta, regar a mano con una duración segura,
decidir si el sistema riega solo y saber cuánta agua queda y cuánta se ha regado, **por
bomba**.

Riego se organiza por bomba (dominio `water`): si la finca tiene varias, arriba se elige la
bomba y el selector de nodo muestra los nodos que esa bomba riega y los que no tienen bomba (su válvula siempre se puede apagar). **La decisión del
modelo va primero y a todo el ancho**: es lo que más importa tener a la vista.

```
┌────────────────────────────────┐
│ Riego          [ Nodo 01   ▾ ] │
│ (Pozo del lote 1)(Tanque)      │  ← solo con más de una bomba
│ ┌ Decisión del modelo ─ [■ No]┐ │
│ └─────────────────────────────┘ │
│ ┌ Válvula ───────┐ ┌ Bomba · Pozo ─────────┐
│ │ Regar a mano … │ │ Hoy 30 L · Desde el alta 1 250 L
│ └────────────────┘ │ [tanque] Disponible 7 400 L (estimado)
│ ┌ Agua hoy ──────┐ │          Capacidad 10 000 L · Medido hace 1 día
│ │ 30,0 litros    │ │ Agua medida ahora [     ] [Registrar]
│ │                │ │ ─────── [Cambiar bomba] [+ Nueva bomba]
│ └────────────────┘ └────────────────────────┘
│ ┌ Agua del pozo · Litros por día ─ (7 días)(30 días) ┐
│ │ ▁▃▅▂▇▁▄                                             │
│ └─────────────────────────────────────────────────────┘
│ Registro de órdenes            │
│ Últimas 24 h                   │
└────────────────────────────────┘
```

Las dos columnas terminan a la misma altura: «Agua aplicada hoy» crece hasta el pie de la bomba,
así no quedan huecos. Los litros por día van a lo ancho, en su propia tarjeta, y los botones de
la administración van al pie de la tarjeta de la bomba.

Debajo, el detalle de cada bloque:

```
┌────────────────────────────────┐
│ Riego          [ Nodo 01   ▾ ] │
│ ┌ Válvula cerrada · En línea ─┐ │  ← la acción va primero
│ │ Regar a mano                │ │
│ │ (5 min)(10 min)(15 min)…    │ │
│ │ [ − ]   5 min · máx. 60 [+] │ │
│ │ [      Regar 5 min        ] │ │  ← primario
│ └─────────────────────────────┘ │
│   — o, con la válvula abierta — │
│ ┌ Regando ahora · En línea ───┐ │
│ │      ( 💧 4:52 restante )   │ │  ← dial solo si está abierta
│ │ Manual · se apaga sola 9:45 │ │
│ │ [      Apagar ahora       ] │ │
│ └─────────────────────────────┘ │
│ ┌ Decisión del modelo ─ [■ No]┐ │  ← interruptor del modo automático
│ │ Modo manual: el modelo solo │ │
│ │ recomienda.                 │ │
│ │ 💧 Riego recomendado        │ │
│ │ Suelo bajo el umbral…       │ │  ← `reason` del core
│ │ hace 12 min · Ver análisis  │ │
│ └─────────────────────────────┘ │
│ Agua aplicada hoy               │
│ Historial de riegos             │
│ ┌─────────────────────────────┐ │
│ │ 7 oct 9:40 · Manual · 5 min │ │
│ │ ✓ Completado                │ │
│ ├─────────────────────────────┤ │
│ │ 6 oct 6:00 · Automático     │ │
│ │ 10 min · ✓ Completado       │ │
│ ├─────────────────────────────┤ │
│ │ 5 oct 17:12 · Manual · 3 min│ │
│ │ ✕ Rechazado: nodo sin agua  │ │
│ └─────────────────────────────┘ │
└────────────────────────────────┘
```

| Bloque | Datos | Acción → endpoint |
|---|---|---|
| Válvula | `valve_open`, `active_command.origin`, `active_command.ends_at`, `online` | Apagar → `POST /irrigation/nodes/{node_id}/commands` con `action: "stop"` |
| Encender | `max_duration_s`; `rain_blocks_irrigation` y `rain_probability_pct` para el aviso de lluvia | Encender → mismo endpoint con `action: "start"`, `duration_s` |
| Decisión del modelo | `automatic_mode`; de la última recomendación `irrigation_recommended`, `reason` y `created_at` | Cambiar el modo → `PATCH /irrigation/nodes/{node_id}/settings`; «Ver análisis» lleva a `/analisis` |
| Historial | `issued_at`, `origin`, `action`, `duration_s`, `status`, `detail` | `GET /irrigation/commands?node_id=` |
| Bomba | `name`, `source_kind`, `max_flow_lpm`, `water_today_l`, `water_total_l` y `level` (`available_l`, `available_pct`, `measured_at`, `used_since_l`) | `GET /water/pumps`; registrar el nivel → `POST /water/pumps/{id}/levels` |
| Litros por día | `days[].water_l`, `total_l` | `GET /water/pumps/{id}/history?days=7` o `30` |

Abajo, la sección de gráficas en vivo es solo del nodo elegido: suelo, válvula y agua
aplicada; si el nodo tiene bomba, son de todos los nodos de esa bomba, porque el agua sale de
ella para todos. En escritorio la válvula y el agua del nodo van a la izquierda y la bomba a
la derecha; el registro de órdenes, a todo el ancho, es una tabla (cuándo, orden, origen,
estado y litros) con las 6 más recientes y «Ver todas»; en celular cada orden es un bloque con
sus rótulos. Un nodo sin bomba lo dice y explica que la
administración se la asigna. El disponible es una estimación del core (la última medición
menos lo regado), y la tarjeta lo dice.

**Salvaguardas visibles** (reflejan las de `AGENTS.md`, no las reemplazan):

- No existe “encender sin límite”: la duración es obligatoria, entre 1 min y el máximo del
  nodo (`max_duration_s`, nunca más de 3600 s), es decir, de 1 a 60 min (60 a 3600 s) (RF-15 de
  [`requisitos.md`](../requisitos.md)).
- Antes de enviar se muestra “Se apagará sola a las …”.
- Si la probabilidad de lluvia prevista es ≥ 70 % (`rain_blocks_irrigation`, lo decide el
  core), la confirmación lo avisa, pero el riego
  manual no se bloquea: decide la persona (DEC-004 de `requisitos.md`, decidida). La
  lluvia solo inhibe el modo automático, y solo por la probabilidad, no por los mm de las
  últimas 24 h.
- Con el nodo desconectado los botones se deshabilitan y se explica por qué.
- Tras enviar, el estado queda en “Enviando orden…” hasta que el nodo confirme
  (`status` del ack); la web no da por abierta la válvula antes de eso.

---

**Administración de bombas** (solo el administrador; la API responde 403 a los demás):
**Nueva bomba** y **Cambiar bomba** abren, en el lugar del panel de la bomba, un formulario
con nombre, fuente (pozo, tanque o red; no se cambia después del alta), capacidad (no en la
red), caudal de la placa y los nodos que riega. Un nodo que ya tenía bomba pasa a la nueva.
Si la API rechaza algo, el aviso dice por qué.

## 5. Alertas — `/alertas`

**Objetivo:** enterarse de lo que requiere atención, encontrar rápido una alerta y marcar lo
que ya se atendió. Funciona como una **bandeja de incidentes**.

```
┌──────────────────────────────────────────────────────────────┐
│ Alertas                                                      │
│ [⛔ 3 Críticas activas][⚠ 2 Advertencias][🔔 5 Sin ver][✓ 3 Resueltas]  ← filtran al tocarlas
│ Activas 5 | Resueltas 3 | Todas 8                            │
│ (⛔ Crítica)(⚠ Advertencia)(ℹ Informativa) [Nodo ▾][Tipo ▾][🔍 Buscar]
│ ┌ HOY · 2 ───────────────────────┐ ┌ ⛔ Crítica · Nueva ──────┐ │
│ │▌⛔ • Riesgo de helada  hace 6 h │ │ Riesgo de helada        │ │
│ │   Crítica · Umbral · nodo-01   │ │ La temperatura llegó…   │ │
│ │▌⚠ Suelo seco      hace 16 h    │ │ Nodo nodo-01 ↗ · Umbral │ │
│ ├ AYER · 3 ──────────────────────┤ │ ✓ Llegó ○ Vista ○ Resuelta│ │
│ │ …                              │ │ [Marcar vista][Resolver]│ │
│ └────────────────────────────────┘ └─────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
```

- **Resumen:** cuatro recuadros (críticas activas, advertencias activas, sin ver,
  resueltas); tocar uno deja la bandeja filtrada por lo que cuenta.
- **Filtros:** estado (pestañas con su cuenta), severidad (varias a la vez), nodo, tipo
  (`kind`: conexión, riego o umbral) y búsqueda por texto sin distinguir tildes. Con un
  filtro puesto se dice cuántas quedan y se ofrece «Quitar filtros».
- **Lista:** agrupada por el día en que llegó cada alerta («Hoy», «Ayer» o la fecha), con
  la barra de color, el ícono y la palabra de la severidad, un punto si sigue sin ver, el
  tipo, el nodo y hace cuánto llegó.
- **Detalle:** sin alerta elegida la lista usa todo el ancho; al elegir una, en escritorio
  su detalle va al lado y se queda fijo al bajar, y en celular se abre debajo de la fila. Trae la descripción, el nodo (enlace a su ficha), el tipo, la fecha, el
  recorrido Llegó → Vista → Resuelta y las acciones que le quedan.
- **Alertas del modelo** (`kind = anomaly`, tipo «Modelo», ADR 0013): el detalle suma de
  dónde salió («Detectada por el modelo quality-0.1.0», que en el piloto solo avisa), qué
  revisión la disparó, los números en que se basó (horas seguidas, la lectura, el salto) y
  la pregunta **«¿Fue correcta?»** con «Sí, había una falla» y «No, estaba bien». La respuesta
  se ve marcada con su fecha y se puede cambiar.

| Datos | Acciones | Estados |
|---|---|---|
| `severity` (`info`/`warning`/`critical`), `kind`, `title`, `description`, `node_id`, `created_at`, `updated_at`, `resolved_at`, `status` (`new`/`seen`/`resolved`) | Marcar vista y Resolver → `PATCH /alerts/{id}`; en las del modelo, «¿Fue correcta?» → `POST /alerts/{id}/feedback` (`check_key`, `model_version`, `evidence`, `feedback`, `feedback_at`) | Sin alertas (“Todo en orden”), ninguna con esos filtros, error al actualizar o al responder |

- Orden: nuevas primero y, dentro de ellas, la más grave primero (lo ordena la API).
- Rojo solo para `critical`; ámbar para `warning`; `teal-700` para `info`. Siempre con la
  palabra de la severidad y del estado.
- Las reglas que generan alertas (umbrales, desconexión) viven en el dominio `alerts` del
  core; aquí solo se muestran.
- **Reglas de alerta** (arriba, antes de las alertas presentes, P-36): primero qué se vigila,
  luego lo que pasó. Una tarjeta compacta por regla con su ícono, el nombre y debajo su
  gravedad (o «Inactiva»), la variable con el umbral en grande («≤ 45 %») y «Ajustar», por
  finca si se ve más de una (`GET /alerts/rules`); el título dice cuántas están activas. Las
  tarjetas crecen para llenar su fila (cinco en escritorio, dos por fila en celular) y no dejan
  una sola con un hueco al lado. Al ajustar, la tarjeta ocupa toda la fila. Debajo, **Alertas presentes**: resumen, filtros y bandeja. «Ajustar» cambia el umbral, la gravedad o si está activa
  (`PATCH /alerts/rules/{id}`) y solo aparece si la regla trae `editable`: quién edita lo
  decide la API ([PROVISIONAL]). El rango del umbral también lo revisa la API y su motivo se
  muestra como aviso.

---

## 6. Nodos y finca — `/nodos`

**Objetivo:** saber qué nodos hay, si están funcionando y cómo está cada uno, de un vistazo.

Es una **planilla**: una tarjeta por nodo con su **kit dibujado en vivo** (la figura
isométrica «Kit del nodo», `docs/marca/figuras/kit-nodo`) y lo esencial al lado.

```
┌────────────────────────────────┐
│ FINCA UTS · PIEDECUESTA        │  ← la finca va arriba, pequeña
│ Nodos              [Registrar pH]
│ 1 de 2 nodos en línea  📍 Ver mapa
│ ┌ Nodo 01 ─────────── ● En línea┐│  ← borde de arriba verde, ámbar o rojo
│ │ Lote norte                    ││
│ │ ┌───────────────────────────┐ ││
│ │ │  kit: tierra con el agua  │ ││  ← el agua en los vidrios sube con la humedad
│ │ │  hasta la humedad, LED,   │ ││    del suelo; LED del color del estado; tierra
│ │ │  mástil, válvula          │ ││    mojada mientras riega
│ │ └───────────────────────────┘ ││
│ │ [Suelo 38,5 %] [Temp. 24,1 °C]││
│ │ [Hum. 71 % HR] [Luz Iluminado]││
│ │ 🕑 Último dato hace 5 s  Señal ▂▄▆ -67 dBm
│ │ 💧 Válvula cerrada   ✓ Sin alertas
│ │ [Ver en el mapa 3D] [Vista]   ││
│ └───────────────────────────────┘│
└────────────────────────────────┘
```

- Con pocos nodos en escritorio, la tarjeta es ancha y pone la figura a la izquierda y los
  datos al lado.
- El estado se dice con palabra e ícono además del color: «En línea», «Sin datos
  recientes» (lecturas viejas) o «Sin conexión».
- El dibujo del kit se carga una vez como símbolo SVG y cada tarjeta lo reusa con su estado
  en variables CSS (`lib/nodeKit.js`); la web no calcula reglas, solo traduce `GET /devices`.

| Datos | Acciones |
|---|---|
| Finca: `name`, `municipality`, `latitude`, `longitude`. Nodo: `node_id`, `name`, `lot`, `online`, `last_seen_at`, `rssi_dbm`, `valve_open`, `latest_reading.*` (suelo, aire, luz, `stale`). Alertas activas por nodo: `GET /alerts?status=new,seen` | “Ver mapa” abre las coordenadas en la aplicación de mapas del celular; “Registrar pH” va a `/nodos/ph` |

**Comparación de los nodos** (debajo de la planilla). Una tarjeta con una variable a la vez
(Suelo, Temperatura o Hum. aire) y la ventana de 1 h, 6 h, 24 h o 7 días (abre en 6 h). Arriba,
una frase con la mayor diferencia entre nodos («Ahora, Nodo 01 está 8,1 % por encima de Nodo
02»); luego una tabla que hace de leyenda, con la raya del color de cada nodo, su valor, cuánto
cambió en la ventana y su mínimo, promedio y máximo; y la gráfica grande, la misma de la
sección de gráficas en vivo. Un nodo sin dato a esa hora dice «Sin dato» y su última lectura con
la hora, nunca «—». Pasar el cursor, el dedo o las flechas por la gráfica cambia la hora de la
frase y de la tabla. En el celular, cada nodo de la tabla es un bloque.

- La ficha muestra siempre la humedad del suelo del nodo. «Suelo · Sensor 1/2» aparecen solo
  si el nodo manda sus sensores por separado (el nodo real tiene un YL-100). Un dato que
  falta dice «Sin dato», nunca «— %».
- La señal se muestra en dBm tal como la reporta el nodo; si se quiere una etiqueta
  (buena/débil), la calcula el core para que todas las pantallas digan lo mismo.
- El alta de fincas, lotes y nodos está en Sistema › Fincas y nodos (sección 10; también con
  `avonitor-farm`, `packages/core/README.md`), igual que editar fincas, lotes y nodos y
  borrar un lote vacío. Dar de baja un nodo o una finca queda fuera de esta versión.

### 6.1 Ficha del nodo — `/nodos/ficha`

**Objetivo:** ver todo de un nodo, pieza por pieza. Se abre desde el nombre o el botón «Ficha
del nodo» de su tarjeta.

```
┌────────────────────────────────┐
│ ‹ Nodos                        │
│ LOTE NORTE · nodo-01           │
│ Nodo 01            ● En línea  │
│ ┌────────────────────────────┐ │
│ │  el kit en grande: la pieza│ │  ← tocar una pieza la elige; el resto se atenúa
│ │  elegida nítida            │ │
│ └────────────────────────────┘ │
│ (Nodo)(Suelo)(Aire)(Luz)(Válvula)  ← la misma elección con teclado
│ ┌ Suelo ─────────────────────┐ │
│ │ Qué es la pieza, en una línea│ │
│ │ Humedad del suelo   38,5 % │ │
│ │ Sonda 1 · Sonda 2           │ │  ← si el nodo manda las dos
│ └────────────────────────────┘ │
│ Variables de Nodo 01 · 6 h     │  ← suelo, temperatura y humedad del aire
└────────────────────────────────┘
```

| Pieza | Qué muestra |
|---|---|
| Nodo | Identificador, último dato (o desde cuándo está sin conexión), señal, firmware y ubicación |
| Suelo | Humedad del suelo y cada sonda |
| Aire | Temperatura y humedad del aire (DHT22) |
| Luz | Si hay luz (LDR) |
| Válvula | Abierta o cerrada, con enlace a Riego |

- En escritorio la figura va a la izquierda y la pieza a la derecha.
- Un nodo que no existe o es de otra finca dice que no se encontró: la lista sale de
  `GET /devices`, que ya filtra por la finca del usuario.

---

## 7. Registro manual de pH — `/nodos/ph`

**Objetivo:** guardar la medición de pH que el agricultor hace con su medidor, porque el
nodo no tiene sensor de pH, y ver cómo va el pH de cada nodo.

```
┌──────────────────────────────────────────────────────────┐
│ ← Nodos   Registro de pH                [Ver en Histórico]│
│ ┌ Nueva medición ───────────┐ ┌ Último pH de cada nodo ──┐ │
│ │ Nodo / lote [Nodo 01 ▾]   │ │ Nodo 01      2 registros │ │
│ │ pH del suelo [ 6.2 ]      │ │ 6,4  +0,3 desde el anterior│ │
│ │ ▁▂▃▄▅▆▇ escala 0–14       │ │ ▁▂▃▄▅▆▇ ▲                │ │
│ │ Fecha y hora [07/10 9:15] │ │ hace 2 h · Ana Pérez     │ │
│ │ Notas (opcional)          │ │ Nodo 02 · Sin registros  │ │
│ │ [      Guardar       ]    │ ├ Registros de pH ─────────┤ │
│ └───────────────────────────┘ │ (Todos)(Nodo 01)(Nodo 02)│ │
│                               │ Fecha  Nodo  pH  Notas   │ │
│                               │ [Ver todos (12)]         │ │
│                               └──────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

- **Último pH de cada nodo:** el valor en grande sobre la escala de 0 a 14, cuántos
  registros tiene, cuánto cambió desde el anterior, cuándo se tomó y quién lo anotó.
- **Historial:** tabla filtrable por nodo, con las 8 más recientes y «Ver todos». En
  celular cada registro es un bloque con rótulos.
- Solo se ven los registros de los nodos de la finca elegida (la API devuelve hasta 100 de
  todas las fincas del usuario y la web se queda con los de esa finca).

| Datos | Acciones | Validación en el formulario |
|---|---|---|
| Entrada: `node_id`, `value`, `measured_at`, `notes`. Lista: `value`, `measured_at`, `notes`, `created_by` | Guardar → `POST /telemetry/manual-readings` | pH entre 0 y 14 con un decimal; fecha no futura; notas ≤ 200 caracteres. El backend vuelve a validar todo |

- La web no interpreta si el pH es bueno o malo: esa regla, si se define, va en el core y
  llega como alerta.

---

## 8. Análisis — `/analisis`

**Objetivo:** ver qué predijo el modelo (riego sí/no), qué recomendó y con qué datos.

| Bloque | Datos | Acción |
|---|---|---|
| Recorrido por etapas | Sensores → Clima → Modelo → Resultado, cada paso con la hora en que pasó por última vez. Tocar un paso muestra sus datos: lo último de cada nodo; la lluvia de 24 h y la probabilidad de 12 h con su consulta; la ficha del modelo; la última recomendación de cada nodo con su probabilidad y motivo. «Anterior» y «Siguiente» recorren las etapas | — |
| Modelo en uso (etapa 3) | `algorithm`, `model_version`, `trained_at`, `metrics` frente a `targets`, `features`. Si la API responde 404 (no hay modelo vigente), el paso dice «Pendiente» y la etapa «Pendiente de integrar»: no es un error, y el riego se enciende a mano | — |
| Historial | Tabla paginada (10 por página, hasta las 100 más recientes de la finca): cuándo, nodo, resultado, probabilidad y origen (programado o a demanda); «Por qué» abre el motivo y las seis `inputs`. En celular cada predicción es un bloque con rótulos | Filtrar por nodo y por resultado (regar / no regar); **Analizar ahora** (`POST /analysis/runs`) |
| Últimas 24 h | Cuántos análisis hubo y cuántos recomendaron regar; gráficas de riego recomendado, humedad del suelo y del aire | Elegir un nodo o todos |

**Recorrido como ruta.** Las etapas son paradas sobre un mapa:

- Un camino serpentea sobre una cuadrícula y une las paradas, numeradas del 1 al 4.
- El tramo hasta la parada elegida va marcado. Por la ruta corren los datos cuando todas las
  etapas están al día, y más rápido mientras se analiza.
- La parada elegida crece, tiene un anillo que late y su nombre va resaltado. Arriba, una línea
  dice que se toca una parada o se recorre con las flechas del teclado.
- **Celular:** la ruta baja en vertical.
- **Alto de la caja de datos:**
  - en escritorio y tableta es el de la etapa más larga, así la página no salta al cambiar de
    parada;
  - en celular solo se pinta la elegida, porque igualar el alto dejaba media pantalla vacía.

**Tabla del historial estable:**

- columnas de ancho fijo;
- la última página se rellena hasta 10 filas;
- el detalle se abre con una entrada suave, sin correr las columnas.

## 9. Reportes — `/reportes` y `/reportes/detalle`

**Objetivo:** resumir el monitoreo de un periodo para revisarlo o compartirlo.

- Formulario: nombre opcional, periodo (7, 30 o 90 días) y nodos incluidos.
- Lista de reportes generados con periodo, nodos, autor y fecha; con más de tres, una
  búsqueda por nombre o autor.
- Detalle:
  - **Cifras clave:** riegos (con la barra de los completos), agua aplicada (estimada con
    el caudal de cada nodo), análisis (con la barra de los que recomendaron regar) y alertas.
  - **Comparación por variable:** una tarjeta por variable con una barra por nodo, del
    mínimo al máximo del periodo y una marca en el promedio, sobre una escala común (del
    menor mínimo al mayor máximo, con margen). Así se ve qué nodo estuvo más seco o más
    caliente.
  - **Detalle por nodo:** la tabla de promedio, mínimo y máximo de cada variable. En
    celular cada variable es un bloque.
  - Botón **Imprimir o guardar PDF**; la impresión oculta la navegación y conserva el color
    de las barras.
  - Botón **Descargar CSV** (`GET /reports/{id}/csv`): el mismo resumen para una hoja de
    cálculo. Mientras el reporte se genera, el aviso lo dice.

## 10. Sistema (solo administrador del sistema)

- **Usuarios** (`/sistema/usuarios`): la lista es lo principal.
  - **Resumen:** usuarios, agricultores, administradores y cuántos no han hecho su primer
    ingreso (deben cambiar la contraseña temporal). En celular, dos cifras por fila.
  - **Búsqueda** por nombre o correo, sin importar tildes ni mayúsculas, y **filtro** por
    tipo de cuenta, con su número. Sin coincidencias, lo dice.
  - **Nuevo usuario** abre el alta encima de la lista; queda abierta después de crear, para
    dar de alta varias cuentas seguidas, y se cierra con **Cerrar**.
  - Alta: crear (nombre, correo, tipo y contraseña temporal, que
    se escribe o se genera con **Generar**: 12 caracteres sin los que se confunden al
    dictarlos); el administrador la entrega en persona y la persona la cambia en su primer
    ingreso (sección 1.1). A un administrador agrícola se le marcan las fincas que verá (si hay
    una sola, viene marcada); sin ninguna no se puede crear. Cada fila dice sus fincas, o «Ve
    todas las fincas» si es administrador del sistema; **Fincas** se las cambia a un
    administrador agrícola en la misma fila (no guarda si quedan vacías o sin cambios).
    Mientras no cambie la contraseña, su fila dice «Debe cambiar la contraseña».
  - **Editar** abre en la misma fila el nombre, el correo y el tipo de cuenta; en la cuenta
    propia no aparece el tipo, para no quedarse sin panel. Al pasar a administrador del
    sistema pierde las fincas asignadas (lo dice); al pasar a administrador agrícola se le
    marcan las fincas. Solo guarda si algo cambió. El correo de otra cuenta y quitarle el
    rol al único administrador los rechaza la API, y el aviso dice por qué.
  - Eliminar con confirmación en la misma fila. No se puede eliminar la cuenta propia ni al
    único administrador.
- **Fincas y nodos** (`/sistema/fincas`): las fincas son lo principal.
  - **Resumen:** fincas, nodos y cuántos están en línea.
  - **Una tarjeta por finca** (dos por fila en escritorio): identificador y municipio, cuántos
    nodos tiene en línea, sus lotes y cada nodo como una ficha con un punto lleno si está en
    línea o solo el contorno si no.
  - **Nueva finca** abre el alta encima de las tarjetas y se cierra con **Cerrar**.
  - Alta: crear una finca (identificador de los tópicos
    MQTT, nombre, municipio y coordenadas, que aceptan coma o punto); arranca con las reglas de
    alerta por defecto. Cada finca lista sus lotes (variedad y área) con los nodos de cada uno,
    y tiene **Agregar lote** (nombre; área y variedad opcionales) y **Agregar nodo**
    (desactivado sin lotes: se elige el lote, identificador, nombre y, si se quiere, latitud y
    longitud, las dos o ninguna). Los identificadores se validan mientras se escriben; los
    repetidos los rechaza la API y el aviso dice por qué. Para que un agricultor vea una finca
    nueva, se le asigna en Usuarios.
  - **Editar finca** abre en la tarjeta el nombre, el municipio y las coordenadas. El
    identificador se muestra pero no se cambia, porque sus nodos lo tienen configurado. Solo
    guarda si algo cambió.
  - **Editar un nodo:** **Editar** en la ficha de cada nodo abre en la tarjeta su lote, su
    nombre y su ubicación. El identificador se muestra pero no se cambia, porque es el que
    tiene configurado el nodo en su portal. Solo guarda lo que cambió.
  - **Editar o borrar un lote:** a la derecha de cada lote, **Editar** abre en la tarjeta su
    nombre, área y variedad (solo guarda lo que cambió; otra variedad queda como resiembra,
    y el formulario lo avisa) y **Borrar** pide confirmar en la misma fila. Un lote con
    nodos o lecturas no se borra: el aviso dice qué nodos mover antes.
  - **Conectar:** **Conectar** en la ficha de cada nodo abre Conectar nodo con ese nodo.
- **Conectar nodo** (`/sistema/conectar-nodo`, [ADR 0014](../arquitectura/decisiones/0014-codigo-de-conexion-del-nodo.md)):
  pensada para el celular, junto al nodo. Se elige el nodo (de todas las fincas; llega elegido
  desde Fincas y nodos) y tres tarjetas lo guían:
  1. **Prepare el código:** **Preparar código** pide uno nuevo con una contraseña nueva. Con el
     broker de producción (TLS) muestra el usuario y la contraseña para darle acceso al nodo en
     la consola de EMQX, con **Copiar** en cada uno; la contraseña va oculta hasta **Ver**. Debajo,
     el código y **Copiar código** (el botón dice «Copiado»; si el navegador no deja, avisa que se
     copie a mano). Avisa que se copie antes de pasar a la red del nodo, que no tiene internet.
  2. **Configure el nodo con el celular:** los cinco pasos del portal (BOOT, red
     `AvoNitor-XXXX`, Wi-Fi de 2,4 GHz, pegar el código, Guardar).
  3. **Prueba en vivo** (cada 5 s, desde que se preparó el código o de los últimos 5 min):
     conexión con el servidor, primera lectura, sensores y señal Wi-Fi, cada uno con ícono y
     palabra (Listo, Esperando, Revisar) y qué revisar; un resumen arriba dice si quedó
     conectado, si espera o si algo falló.
- **Levantamiento** (`/sistema/levantamiento`, [ADR 0012](../arquitectura/decisiones/0012-levantamiento-y-geometria-de-la-finca.md)):
  se camina la finca que se ve con el celular y se marca lo que hay en ella.
  - **Marcar:** chips con el tipo (lindero, lote, fuente de agua, tubería principal, lateral,
    válvula, hilera, árbol, sitio de nodo, referencia) y una línea que dice cómo marcarlo. El
    contorno de un lote pide el lote; los demás tipos (menos el lindero) lo aceptan opcional.
    Nombre opcional y, en una hilera, la distancia entre árboles. El sitio de nodo pide además
    el **Nodo** (opcional, entre los de la finca): con el nodo elegido no se pide el lote, va
    en el del nodo, y un nodo que ya tiene sitio aparece «(ya tiene sitio)» sin poder elegirse.
  - **GPS:** se enciende con **Encender GPS** (antes no se pide la ubicación). Muestra la
    precisión (± m) con su nivel: buena hasta 5 m, regular hasta 10 m, señal débil por encima.
    **Marcar punto** guarda el promedio de las lecturas de los últimos 10 s, pesado por su
    precisión. Con la señal débil pide confirmar («Marcar igual»); si mejora, deja de
    preguntar. Sin permiso, sin HTTPS o sin GPS, dice qué hacer. **Escribir coordenadas**
    agrega un punto a mano (escritorio, otro mapa).
  - Debajo, cuántos puntos van y cuántos faltan (uno, dos o tres según la figura);
    **Deshacer**, **Descartar** y **Guardar**. Al guardar, un aviso con lo que midió la API
    y otro si algo parece un error de captura.
  - **Sin red:** lo que se está marcando queda en el navegador (recargar no lo borra) y lo
    guardado sin conexión queda en cola: «N elementos sin enviar» con **Enviar ahora**, y se
    envía solo al volver la red. Se ve en el plano mientras tanto. Si la API rechaza uno, se
    descarta con el motivo. Todo va por finca.
  - **Plano:** lo levantado en planta, con el norte arriba y barra de escala; lo que se está
    marcando va punteado y la posición del celular con un círculo del tamaño de su
    precisión. No tiene fondo de mapa. **Tocar el plano** pone un punto donde se tocó (sin
    precisión de GPS): suma un vértice o, en una válvula o un sitio de nodo, mueve el punto.
    Sin nada levantado, el plano se centra en la ubicación de la finca. Así se dibuja el
    terreno desde el computador; en las pruebas del 23/11 no se pudo modificar sin caminarlo.
  - **Lista:** cada elemento con su nodo (en un sitio de nodo), su lote, sus medidas (área, largo, árboles) y sus
    advertencias. Tocarlo lo resalta en el plano; **Borrar** confirma en la misma fila.
  - **Corregir** (sirve en el escritorio, en la oficina): abre en la fila el nombre, la
    distancia entre árboles de una hilera y un renglón por punto con su latitud y longitud,
    para cambiarlo o quitarlo, más **Agregar punto**. El plano dibuja punteada la figura
    corregida sobre la guardada. Guarda solo lo que cambió y la API vuelve a medir. El tipo y
    el lote no se cambian: se borra y se marca de nuevo.
  - En escritorio el plano queda a la derecha y acompaña al bajar.
- **Sensores** (`/sistema/sensores`), en tres vistas:
  - **Salud:** por nodo, lecturas recibidas en la última hora, pérdida de datos y estado de
    cada sensor (YL-100, DHT22, LDR) y actuador (relé, caudalímetro por instalar). Sin
    nodos, dice que aparecerán al darlos de alta.
  - **Kit por nodo:** qué sensores lleva cada nodo, con la clave de cada uno (`soil_1`,
    `soil_2`…), y si el kit está **Definido** o es el **De fábrica** del firmware.
    **Definir kit** o **Cambiar kit** abre un contador por componente del catálogo, de 0 al
    tope que fija el core. **Guardar kit** se activa solo si el kit cambió y lleva al menos
    un sensor. El kit documenta el hardware: cambiarlo no reconfigura el nodo.
  - **Catálogo:** cada componente con lo que mide, cuántos caben por nodo y sus
    especificaciones (señal, pin, rango, precisión).
- **Servicio climático** (`/sistema/servicio-climatico`): arriba lo que trae el servicio, abajo si responde.
  - **Lluvia y evapotranspiración · últimas 72 h** (`GET /weather/hours`, la finca que se
    ve): son las horas que el core le pasa al modelo de riego.
    - Cuatro cifras con las mismas sumas que hace el modelo (`hourly_features.py`): lluvia
      de 72 h (y de 24 h), ET0 de 24 h, balance de 72 h (lluvia menos ET0, en color de déficit
      si es negativo) y horas desde la última hora con 1 mm o más.
    - Gráfica de barras de cada hora: lluvia hacia arriba y ET0 hacia abajo, con las
      medianoches marcadas y la escala de cada lado. Una hora sin dato va rayada.
    - Al pasar el puntero, o con el teclado, la línea de arriba dice la hora, su lluvia y su
      ET0; sin puntero, la última.
    - Dice cuántas de las 72 horas están guardadas. El pronóstico va en la tarjeta
      siguiente.
  - **Pronóstico · próximas 24 h** (`GET /weather/forecast`): el pronóstico con el que el
    riego decide en esta hora.
    - Tres cifras: la lluvia esperada y la probabilidad máxima (las sumas que da el core, las
      mismas que recibe el modelo) y cuándo se emitió.
    - Si el modelo lo está usando o, con más de 3 h, que está vencido y decide sin clima.
    - La misma gráfica de barras, hora por hora; la lectura agrega la probabilidad de lluvia.
    - Sin pronóstico guardado, un aviso de que la tarea horaria lo traerá.
  - **Cifras clave:** éxito de las consultas en 24 h, latencia típica (la mediana de las
    últimas consultas, para que una muy lenta no la arrastre) y fallas recientes.
  - **Proveedor:** medidor del éxito en 24 h, estado y último dato válido.
  - **Clima de la finca** que se ve: lluvia de 24 h y probabilidad de 12 h
    (`GET /weather/today`), con la antigüedad de la consulta de la que salen. Aclara que el
    modelo usa el pronóstico de 24 h y que sin una consulta de menos de 3 h decide sin clima.
  - **Últimas consultas:** gráfico de barras de la latencia, de la más vieja a la más nueva,
    con el valor sobre cada barra; una falla va en rojo rayado y a toda altura. Debajo, el
    registro.
  - **Probar conexión.**
  - Antes de la primera consulta dice «Sin consultas todavía» (no «Con fallas») y el
    medidor queda apagado. Si la prueba falla, la falla queda registrada y aparece en el
    gráfico y en la lista.
