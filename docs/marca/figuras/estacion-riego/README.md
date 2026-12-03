# Figura «Estación de riego»

Ilustración isométrica de la sección «Riego seguro» de la presentación (`apps/web`, ruta
`/inicio`). Muestra un banco de prueba con la estación de riego tal como se arma:

- la caja del nodo abierta, con el ESP32 y el módulo de relé;
- la fuente de 12 V;
- la línea de agua: llave de bola, filtro, manómetro, electroválvula, flujómetro y
  reductor al tubo de goteo;
- el aguacate en su maceta, con el gotero y la sonda de humedad;
- un temporizador de cuadrante.

Se dibuja con el kit del skill `/anatomy` de Claude Code (licencia MIT)
y usa la paleta de [`LogoV1.jpeg`](../../LogoV1.jpeg).

La web no ejecuta este código. Usa el SVG que el código genera:

| Archivo | Qué es |
|---|---|
| `apps/web/src/features/landing/safety/station.svg` | La figura, generada por `build.mjs`. No se edita a mano |
| `apps/web/src/features/landing/figure-palette.css` | Colores claros y oscuros de las figuras (variables `--anatomy-*`), compartidos con «Recorrido de un dato» |
| `apps/web/src/features/landing/safety/station.css` | Estilos de las partes vivas |
| `apps/web/src/features/landing/safety/stationLive.js` | Agujas, paletas, gotas y LED según el guion de `safetyTimeline.js` |
| `apps/web/src/features/landing/safety/IrrigationStation.jsx` | Inserta el SVG y lo anima |

## Qué se mueve

El SVG trae ganchos `data-part` para lo que se mueve. En `data-geometry` trae la cámara y
los puntos de cada cuadrante, así que la web pinta con la misma proyección:

| Parte | Qué cuenta |
|---|---|
| `led-wifi` | Señal del nodo: encendiendo, en línea o sin conexión |
| `led-relay` y `coil` | Relé con corriente y bobina de la electroválvula energizada |
| `gauge-needle` | Presión de la línea; baja un poco cuando corre el agua |
| `flow-blades`, `flow-water` | Paletas del flujómetro, que giran mientras pasa agua |
| `timer-needle` | Minutos que faltan de la orden de riego |
| `drops`, `wet` | Gotas del gotero y tierra mojada que se seca despacio |

## Regenerarla

Hace falta Node y el skill instalado en `~/.claude/skills/anatomy`. Si está en otro
lugar, se indica con `ANATOMY_DIR`. Desde esta carpeta:

```bash
node build.mjs --audit                        # escribe station.svg y prueba la geometría
node build.mjs --preview /tmp/station.html    # además, una página suelta para revisar
node build.mjs --preview /tmp/dark.html --dark
```

`--audit` debe terminar en `audit passed`. Revisa choques entre piezas, extremos de tubos y
cables sin apoyo, pliegues y orden de pintado. Con la vista previa, el skill también
revisa que cada línea termine sobre algo:

```bash
node ~/.claude/skills/anatomy/scripts/lines.mjs /tmp/station.html   # debe decir «line ends: 0»
```

## Organización

| Archivo | Contenido |
|---|---|
| `scene.mjs` | Cámara y medidas: dónde va cada pieza en el banco |
| `draw.mjs` | Ayudas de dibujo de [`../comun/drawing.mjs`](../comun/) para esta figura |
| `parts/bench.mjs` | Banco, regla y placa (con `../comun/bench.mjs`) |
| `parts/node.mjs` | Caja del nodo, ESP32, relé, prensaestopas y cables internos |
| `parts/power.mjs` | Fuente de 12 V y sus cables |
| `parts/line.mjs` | Línea de agua y sus accesorios |
| `parts/pot.mjs` | Maceta, aguacate, gotero y sonda |
| `parts/timer.mjs` | Temporizador de cuadrante |
| `parts/cables.mjs` | Cables de la caja a la electroválvula, a la sonda y al temporizador, y el tubo de goteo |
| `build.mjs` | Arma la figura, agrega los ganchos vivos y escribe el SVG |

Lo que comparte con las demás figuras está en [`../comun/`](../comun/): `kit.mjs` (carga el
kit del skill), `drawing.mjs` (ayudas para dibujar y registrar cada pieza para el audit),
`bench.mjs` (el banco), `avocado.mjs` (el aguacate) y `gland.mjs` (prensaestopas).
