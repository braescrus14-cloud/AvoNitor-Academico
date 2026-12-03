# Figura «Recorrido de un dato»

Ilustración isométrica de la sección «Cómo funciona» de la presentación (`apps/web`, ruta
`/inicio`). Es una maqueta sobre un banco que muestra el sistema completo:

- un bloque de tierra con su marco de aluminio, el aguacate, dos sondas capacitivas de
  humedad y la estaca con el gotero;
- el nodo ESP32 en su mástil: la caja con su LED, la antena, el abrigo del DHT22 y la
  cúpula del sensor de luz, con los prensaestopas por donde salen los cables;
- la electroválvula con su solenoide, su llave de paso y el tubo de goteo hasta la estaca;
- la regleta, el router Wi-Fi con sus antenas y el servidor donde corre el modelo, unidos
  por un cable de red;
- el celular en su base, donde llega la alerta.

Se dibuja con el kit del skill `/anatomy` de Claude Code (licencia MIT)
y usa la paleta de [`LogoV1.jpeg`](../../LogoV1.jpeg).

## El recorrido

`route.mjs` arma la ruta del dato. Por los cables, la ruta sigue el cable real. Entre
antenas, el dato va por el aire en un arco:

| Paso | Recorrido |
|---|---|
| Mide | Sonda → su cable → nodo → antena |
| Analiza | Por el aire al router → cable de red → servidor |
| Riega | Servidor → router → por el aire al nodo → cable de la electroválvula → solenoide |
| Avisa | El nodo reporta → router → servidor → router → por el aire al celular |

La ruta es fiel al sistema. El nodo habla por Wi-Fi con el router, el modelo corre en el
servidor y el relé del nodo acciona la válvula. Las alertas llegan al celular a través del
router.

## En la web

La web no ejecuta este código. Usa el SVG que el código genera:

| Archivo | Qué es |
|---|---|
| `apps/web/src/features/landing/flow/bench.svg` | La figura, generada por `build.mjs`. No se edita a mano |
| `apps/web/src/features/landing/figure-palette.css` | Colores claros y oscuros de las figuras (variables `--anatomy-*`) |
| `apps/web/src/features/landing/flow/bench.css` | Ruta, pulso y partes vivas |
| `apps/web/src/features/landing/components/FlowDiagram.jsx` | Inserta el SVG, mueve el pulso y enciende cada estación |

En `data-geometry`, el SVG trae tres datos:

- `route`: la ruta en pantalla (el `d` de una polilínea);
- `stations`: dónde queda cada estación;
- `lengths`: a qué largo de la ruta queda cada estación.

Los largos se miden en el generador. La ruta pasa varias veces por el mismo sitio, así que
buscarlos en la página por cercanía podría dar con la vuelta equivocada.

Las piezas de cada estación llevan `data-station`. La web pasa al tono `lit` del kit las
piezas de la estación activa. También pone `data-on` en sus partes vivas:

| Parte | Estación | Qué cuenta |
|---|---|---|
| `led-node` | Mide | El nodo lee y envía |
| `led-router`, `led-server-*` | Analiza | El servidor recibe y el modelo decide |
| `wet` | Riega | La tierra se moja bajo el gotero y se seca despacio |
| `notice` | Avisa | La notificación aparece en el celular |

## Regenerarla

Hace falta Node y el skill instalado en `~/.claude/skills/anatomy`. Si está en otro
lugar, se indica con `ANATOMY_DIR`. Desde esta carpeta:

```bash
node build.mjs --audit                     # escribe bench.svg y prueba la geometría
node build.mjs --preview /tmp/flow.html    # además, una página suelta para revisar
node ~/.claude/skills/anatomy/scripts/lines.mjs /tmp/flow.html   # debe decir «line ends: 0»
```

`--audit` debe terminar en `audit passed`. La vista previa sigue el tema del sistema
(`prefers-color-scheme`). Para verla oscura, `capture.mjs` del skill recibe `--theme dark`.

## Organización

| Archivo | Contenido |
|---|---|
| `scene.mjs` | Cámara y medidas: dónde va cada pieza en el banco |
| `draw.mjs` | Ayudas de dibujo de [`../comun/drawing.mjs`](../comun/) para esta figura |
| `parts/soil.mjs` | Bandeja, tierra, marco, aguacate, sondas y gotero |
| `parts/node.mjs` | Mástil, caja del nodo, antena, abrigo del DHT22, sensor de luz y prensaestopas |
| `parts/valve.mjs` | Electroválvula, solenoide, llave de paso y tubería de entrada |
| `parts/server.mjs` | Regleta, router y servidor |
| `parts/phone.mjs` | Celular y su base |
| `parts/cables.mjs` | Cables de las sondas, de la válvula y del DHT22, tubo de goteo, cable de red y cables de corriente |
| `route.mjs` | Recorrido del dato y su proyección en pantalla |
| `build.mjs` | Arma la figura, agrega las partes vivas y escribe el SVG |

Lo que comparte con «Estación de riego» está en [`../comun/`](../comun/): el kit, las
ayudas de dibujo, el banco, el aguacate y los prensaestopas.
