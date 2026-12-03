# Consola de la finca

Vista general de la finca (`/`) desde el
[ADR 0006](../arquitectura/decisiones/0006-consola-3d-web.md): una consola de análisis con
el mapa de la finca en el centro, en la línea de las herramientas de investigación de
incidentes. Es la única vista con este formato; las pantallas de trabajo (Nodos, Riego,
Alertas, Análisis, Histórico, pH, Reportes, Sistema) son páginas completas, como en
[`pantallas.md`](pantallas.md), con sus gráficas de las últimas 24 h.

## Distribución

```
Escritorio con alto suficiente (≥ 1200 × 720 px)
┌──────────────────────────────────────────────────────────────────────────┐
│ AvoNitor │ Centro de control · Finca UTS │ 18 oct – 19 oct │ Finca Nodos 1/2│
│          Riego  Alertas 1  Análisis  Histórico      ● En vivo  🔔  Más  (A)│
├──────────────────────────────────────────────────┬───────────────────────┤
│ (N) ● En vivo  💧 Regando: Nodo 01  [escala]      │ Resumen  Capas  Clima │
│                                                  │ ───────────────────── │
│              MAPA 3D DE LA FINCA                 │ Panel de la pestaña   │
│      relieve · árboles · red de riego · nodos    │ (ficha, lista de      │
│        [Nodo 01 · 38,5 % · Regando]              │  nodos, controles)    │
│                                  [2D|3D] + − ⛶   │                       │
├──────────────────────────────────────────────────┤                       │
│ [▶ Reproducir] [⏭ Siguiente] [1 h/s] [24 h] [● Vivo│                       │
│ ════╪══|═══════|════════════════════════▲ Ahora │                       │
│ Suelo (%)       │ Temperatura (°C) │ Agua (L)    │ Eventos clave      12 │
│ ╱╲__╱‾‾  │      │ ‾╲__╱‾   │       │ __╱‾‾ │     │ 💧 Riego · 05:30      │
└──────────────────────────────────────────────────┴───────────────────────┘
```

- **Cuenta (A):** el nombre, el tipo de usuario, el cambio de modo claro u oscuro y
  «Cerrar sesión». El modo va ahí y no como botón suelto para no quitarles sitio a las
  pestañas.
- **Celular (< 768 px):** barra superior reducida (marca, «En vivo», alertas y cuenta),
  mapa arriba (52 % del alto, entre 300 y 520 px), línea de tiempo con gráficas, el panel
  y la barra inferior con las cinco pestañas principales; el avatar abre el menú completo.
  Todo se desplaza.
- **Tableta y escritorio bajo (desde 768 px, o con menos de 720 px de alto):** misma
  columna, con el mapa más alto (58 %), las gráficas en columnas y el panel en dos
  columnas. Las pestañas de la barra muestran solo el ícono por debajo de 1440 px (las ocho
  del administrador con su nombre, la finca y el avatar necesitan unos 1360 px); las fechas
  de la ventana, que repiten la línea de tiempo, aparecen desde 1680 px.
- **Escritorio (≥ 1200 × 720 px):** la consola cabe en la pantalla; panel de 360 px
  (400 px desde 1600 px) y registro de eventos al lado de las gráficas. El panel se
  desplaza si no cabe; sus pestañas (Resumen, Capas, Clima) siempre quedan a la vista.
  Cada evento lleva el título en una línea y, debajo, el detalle con la hora.

## Contenido

- **Panel lateral:** Resumen (ficha del instante: nodos en línea, riego, agua de la
  ventana y alertas; recomendación del modelo y lista de nodos), Capas del mapa y Clima.
- **Gráficas:** humedad del suelo por nodo, temperatura del aire y agua aplicada.
- **Registro:** eventos clave (riegos, alertas y análisis).

## Páginas de trabajo

| Página | Gráficas de las últimas 24 h |
|---|---|
| Nodos `/nodos` | Suelo, temperatura y humedad por nodo; cada ficha abre el nodo en el mapa 3D o su «vista del nodo» |
| Riego `/riego` | Suelo del nodo elegido, válvula de cada nodo, agua aplicada |
| Análisis `/analisis` | Riego recomendado, suelo, humedad del aire |
| Alertas, Histórico, pH, Reportes, Sistema | Ninguna (el histórico tiene su propia gráfica de cualquier periodo) |

En las páginas, cada gráfica va en su propio panel, a lo ancho:

- **Encabezado:** qué muestra y cómo leerla, por ejemplo «Arriba, la válvula estaba abierta…».
- **La gráfica, grande:**
  - una línea por nodo, con un color distinto para cada uno hasta cinco nodos;
  - con un solo nodo, la línea toma el color de la variable;
  - la línea se corta donde faltan datos por más de 2 h, y un dato aislado se marca con un punto;
  - los escalones nombran sus estados («Abierta» y «Cerrada», «Regar» y «No regar»).
- **Leyenda al lado** (debajo en el celular), con una fila por nodo:
  - su valor;
  - el resumen de la ventana: mínimo, promedio y máximo; el tiempo abierta; cuántos análisis
    pidieron regar; o los litros.
- **Cursor compartido:** pasar el cursor o el dedo por una gráfica mueve la misma hora en todas
  las de la tarjeta, y la tarjeta dice qué hora se está viendo. Al salir, vuelven al presente.

El nodo elegido es el mismo en el mapa y en todas las páginas.

## Mapa

- **Capas** (pestaña Finca → Capas): árboles, humedad del suelo (con opacidad), lluvia y
  suelo seco, red de riego (con opacidad), señal Wi-Fi, límites de lotes, etiquetas y bosque.
- **Lluvia y suelo seco:** muestran el clima y los sensores del instante que se ve.
  - **Lluvia** (`GET /weather/hours`, la lluvia observada de esa hora): caen gotas, el cielo
    se encapota, la neblina se acerca y el suelo se oscurece y brilla. Cuanto más llueve,
    más fuerte se ve, hasta 7,6 mm/h (lluvia fuerte). La leyenda dice los mm de la hora.
  - **Suelo seco** (la humedad que miden los nodos): grietas alrededor del nodo, polvo que
    flota y copas de aguacate más pálidas. Usa la misma escala que la capa de humedad, al
    revés: con 15 % o menos, todo el efecto.
  - Son ayudas visuales: no deciden nada del riego ni de las alertas.
- **Nodos:** poste con luz que destella con cada lectura; etiqueta-botón con nombre,
  humedad, «Regando» y alertas. Tocarla selecciona el nodo y la cámara vuela hasta él.
- **Riego:** con la válvula abierta el agua corre por la tubería y gotea junto a los
  árboles del lote.
- **Luz:** el sol y el cielo siguen la hora que muestra la línea de tiempo. De noche
  (18:00 a 6:00) alumbra una luna fría (`--scene-moonlight`): el cielo queda oscuro pero el
  terreno, los árboles y la lluvia se siguen leyendo.
- **Controles:** brújula (mirar al norte), 2D/3D, acercar, alejar y pantalla completa.
- **Vista del nodo:** la cámara baja a la altura de los árboles y aparece el visor con las
  lecturas que envía el nodo, señal y número de secuencia. Esc la cierra.
- Sin WebGL se muestra el croquis 2D.

## Línea de tiempo

- Arranca **en vivo**. Arrastrar el cabezal, tocar una gráfica, usar las flechas o un
  evento del registro lleva la consola a ese instante.
- **Reproducir** avanza a 1 min/s, 10 min/s, 1 h/s o 6 h/s y vuelve sola a en vivo al
  llegar al presente. «Siguiente evento» salta al próximo riego, alerta o análisis. Los dos
  botones llevan ícono y texto (40 px de alto); en el celular la fila baja a dos líneas.
- Ventanas de **24 h** y **7 días** con puntos horarios.
- Las marcas sobre la pista distinguen riegos, alertas y análisis por color y por su
  nombre al pasar el cursor; el registro los lista con texto.
