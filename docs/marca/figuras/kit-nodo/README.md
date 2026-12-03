# Figura «Kit del nodo»

Ilustración isométrica de la vista **Nodos** de la web (`/nodos`): el kit de un nodo tal
como se monta en el campo. Lleva el bloque de tierra con el aguacate y las dos sondas de
humedad, el nodo ESP32 en su mástil (antena Wi-Fi, sensor de luz y abrigo del DHT22) y la
electroválvula con su llave de paso, sobre un banco a su medida.

Reusa las piezas de [«Recorrido de un dato»](../recorrido-dato/README.md), sin el router,
el servidor ni el celular, y su cámara, con el encuadre recortado al kit. Se dibuja con el
kit del skill `/anatomy` de Claude Code (licencia MIT), con la paleta de las figuras de la
presentación (`apps/web/src/features/landing/figure-palette.css`).

```bash
node build.mjs                          # escribe apps/web/src/features/devices/kit/node-kit.svg
node build.mjs --audit                  # además prueba la geometría (debe decir «audit passed»)
node build.mjs --preview vista.html     # página suelta para revisarla; --dark, --irrigating
```

La web no ejecuta este código; usa el SVG generado:

| Archivo | Qué es |
|---|---|
| `apps/web/src/features/devices/kit/node-kit.svg` | La figura. No se edita a mano |
| `apps/web/src/features/devices/kit/node-kit.css` | Estilos de las partes vivas |
| `apps/web/src/features/devices/kit/nodeKitSvg.js` | El SVG listo para usarse como símbolo |

## Partes vivas

No hay JavaScript que anime la figura: cada parte lee variables CSS que la web pone en el
contenedor de cada nodo (`lib/nodeKit.js`). Así un solo `<symbol>` sirve para todas las
tarjetas de la planilla.

| Variable | Parte | Qué muestra |
|---|---|---|
| `--kit-led` | `data-part="led"`, en la caja del nodo | Color del estado: en línea, sin datos recientes o sin conexión |
| `--kit-soil` (0 a 1) | `data-part="moisture"`, en los vidrios del bloque | Hasta dónde llega el agua: la humedad del suelo |
| `--kit-irrigating` (0 o 1) | `data-part="wet"`, bajo el gotero | Tierra mojada mientras la válvula está abierta |

La franja de agua es la franja llena de los dos vidrios que se ven, recortada con su propio
contorno y bajada según `--kit-soil`: en esta cámara la altura es solo un corrimiento
vertical en pantalla, así que lo que queda es la franja hasta la humedad.

Las piezas que se pueden tocar en la ficha del nodo (`/nodos/ficha`) llevan
`data-hotspot`: `soil` (sondas), `air` (abrigo del DHT22), `light` (sensor de luz), `valve`
(electroválvula y tubería) y `node` (caja, mástil y antena).
