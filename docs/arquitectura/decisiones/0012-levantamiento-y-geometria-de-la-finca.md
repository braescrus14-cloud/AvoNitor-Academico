# 0012 · Levantamiento en campo y geometría real de la finca

**Estado:** propuesta · 2026-11-22 · cambia lo que dibuja el mapa 3D ([ADR 0006](0006-consola-3d-web.md)); no cambia `contracts/`

## Contexto
El mapa 3D quiere mostrar la finca real: el terreno y sus dimensiones, los lotes, las líneas de riego, los
cultivos y los nodos. Hoy casi todo es estimado (`apps/web/src/lib/farmLayout.js`):

- **Lo único medido** son las coordenadas del centro de la finca y de cada nodo.
- **La finca** es un rectángulo alrededor de los nodos, con 45 m de margen.
- **Cada lote** es el contorno de los árboles más cercanos a su nodo.
- **Los árboles** van en surcos cada 7 m, con la misma orientación en toda la finca.
- **El relieve** es ruido estilizado (`lib/noise.js`).
- **En la base de datos**, `plots` guarda solo `name` y `area_ha`.

Ninguna API da el lindero de una finca privada. Las fuentes que existen:

| Fuente | Da | Límite |
|---|---|---|
| GPS del navegador del celular | Puntos de la finca recorriéndola: 3 a 10 m a cielo abierto, sin red de datos | Hay que caminarla. La altura del GPS no sirve para el relieve |
| [Open-Meteo Elevation API](https://open-meteo.com/en/docs/elevation-api), el proveedor del clima | Altura del Copernicus DEM GLO-90 | Unos 90 m por celda: en una finca de 5 ha da solo la pendiente general. Mide la superficie, árboles incluidos |
| Catastro del IGAC (datos abiertos) | Geometría del predio | Cobertura por confirmar. Está atada a un propietario, que es un dato personal |
| Imagen satelital (Esri, Mapbox, Sentinel-2) | Una foto para dibujar encima | Licencia, atribución y un origen nuevo en la CSP |

## Decisión
1. **Levantamiento en campo desde el celular.** Una página `/sistema/levantamiento`, para `admin` y técnico, recorre la finca con el GPS del navegador:
   - cada punto promedia unos segundos de lecturas y guarda su precisión;
   - si la precisión es peor que un umbral configurable (10 m [PROVISIONAL]), avisa antes de marcar;
   - sin conexión, el levantamiento queda como borrador en el celular y se envía al volver la red.
2. **Una tabla de elementos de la finca**, `farm_features`, en el dominio `farms`. Así un tipo nuevo no pide otra migración.
   - `kind`: `boundary`, `plot`, `water_source`, `main_line`, `lateral_line`, `valve`, `tree_row`, `tree`, `node_site` o `landmark`.
   - `geometry`: GeoJSON (`Point`, `LineString` o `Polygon`) en longitud y latitud, en una **columna JSON**. Sin PostGIS: con pocas decenas de elementos por finca, el cálculo cabe en Python, y PostGIS sería otra extensión que operar.
   - `plot_id` y `node_id` opcionales, `properties` (diámetro de la tubería, marco de siembra, variedad, caudal), `accuracy_m`, `captured_at` y `captured_by`.
3. **El core valida y calcula, no la web:**
   - que el polígono esté cerrado y no se cruce, que el lote quede dentro de la finca y que el sitio del nodo quede dentro de su lote;
   - el área de cada lote y del lindero, el largo de cada línea y las distancias.

   El área calculada reemplaza a `area_ha` escrita a mano.
4. **La API** lista, crea, edita y borra elementos de una finca. Solo los pueden tocar `admin` y técnico; una finca ajena responde 404.
5. **El mapa 3D** dibuja lo medido y deja marcado como estimado lo que falte, como hoy lo hace con los nodos sin coordenadas (`estimated`). Una finca sin levantamiento se ve igual que hoy.
6. **Fuera de esta decisión**, cada una con su propio ADR si se hace:
   - el relieve de Open-Meteo, que pediría el core para que la CSP no cambie;
   - la imagen satelital;
   - la importación del catastro del IGAC.

## Consecuencias
- **Permisos de la web:** `apps/web/security-headers.conf` pasa `geolocation=()` a `geolocation=(self)`. El navegador da la ubicación solo en HTTPS.
- **Datos personales:** la ubicación de quien camina no se guarda, solo los puntos marcados de la finca. Igual, la política de `features/legal` lo menciona y sube `LEGAL_VERSION`.
- **Entregas, cada una en su PR:**
  1. core (`farm_features`, migración, validación y cálculo);
  2. API;
  3. la página de campo en el celular;
  4. el editor en escritorio;
  5. el mapa 3D.
- **Por decidir antes de la entrega 1:**
  - si una zona de riego es un lote o si un lote puede tener varias válvulas (`irrigation_zones`);
  - quién más, además de `admin`, puede levantar una finca.
- **Lo que no resuelve:** el relieve fino y la posición de cada árbol. Para eso haría falta un vuelo de dron (fotogrametría).
