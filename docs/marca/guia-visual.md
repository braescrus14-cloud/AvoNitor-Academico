# Guía visual de AvoNitor

**Sistema de identidad para la aplicación web, el CIAI Hub, las presentaciones y el repositorio.**\
Versión 1.2 · 25 de noviembre de 2026

## 1. Propósito

Esta guía recoge el lenguaje visual desarrollado para AvoNitor y lo traduce en reglas prácticas para construir la plataforma. La identidad combina señales de agricultura, riego y sensores con una interfaz clara para consultar datos y tomar decisiones.

El sistema puede representar aguacate y otros cultivos. Los símbolos de fruto, hoja, brote, campo, agua y sensores son recursos visuales; no implican que el prototipo prediga producción, plagas o enfermedades.

## 2. Estado de la identidad

El logo oficial es **LogoV1** ([`LogoV1.jpeg`](LogoV1.jpeg)): la A verde con la hoja, el nombre en verde noche y la línea «Monitoreo de cultivos y riego automatizado» entre dos trazos de circuito. Las propuestas anteriores (`Propuesta_logo_1` a `4` y `Logo_AvoNitor_*`) quedan como historia de la exploración y no se usan en la plataforma.

La paleta de la sección 4 conserva el verde del logo como identidad y lo equilibra con neutros y colores de apoyo. El cambio salió de las pruebas de la plataforma del 23 y 24 de noviembre de 2026: con fondos, textos, navegación y botones todos verdes, la interfaz se veía saturada y no se distinguían los módulos ni los estados.

## 3. Principios visuales

- **Agricultura primero:** hojas, brotes, suelo, agua y filas de cultivo identifican el dominio.
- **Tecnología como acento:** nodos, pulsos y circuitos muestran monitoreo; no deben dominar la interfaz.
- **Simple y legible:** formas planas, pocos detalles y espacios claros entre elementos.
- **Multi cultivo:** usar símbolos genéricos de planta, suelo, agua o sensor en pantallas que representen la plataforma completa. Reservar el aguacate para contenido específico de ese cultivo.
- **Información antes que decoración:** color e ilustración ayudan a leer datos, estados y acciones; no compiten con ellos.

## 4. Paleta de color

### Colores de marca

Cada color cumple una función. El verde ya no es el fondo de todo: marca la identidad, la acción principal y lo que está bien.

| Token | HEX | Uso recomendado |
|---|---|---|
| `avocado-600` | `#4E8F3A` | Verde aguacate de la marca: degradado, íconos grandes y texto grande |
| `avocado-700` | `#3D7A2C` | Botón principal, enlaces, etiquetas y estados activos (texto normal permitido) |
| `avocado-800` | `#2F6A22` | Hover del botón principal y texto del estado «correcto» |
| `leaf-500` | `#6BAF45` | Verde hoja: acentos agrícolas, series y botón principal en modo oscuro |
| `leaf-300` | `#A6D07F` | Acento sobre superficies oscuras |
| `leaf-100` | `#E4F1D8` | Fondo del estado correcto, chips y bandas |
| `cream-50` | `#F7F5EE` | Crema natural: fondo principal claro |
| `cream-100` / `cream-200` | `#F1EFE7` / `#EAE7DD` | Superficies suaves y hundidas |
| `line-200` / `line-300` | `#E3DFD3` / `#C9C4B5` | Bordes, divisores y cuadrículas |
| `graphite-900` | `#2E2E2E` | Gris oscuro: texto principal, títulos y barra de navegación |
| `graphite-700` / `graphite-500` | `#4A4A45` / `#66655E` | Texto secundario y de apoyo |
| `graphite-950` | `#1A1F18` | Fondo de la presentación |
| `water-600` | `#2D7D9A` | Azul riego: agua en gráficas e íconos |
| `water-700` | `#276C86` | Texto de información y humedad (texto normal permitido) |
| `water-100` | `#DCEDF3` | Fondo de información y agua |
| `corn-500` | `#D9B44A` | Amarillo cultivo: botón de llamada a la acción en la presentación y advertencias en la navegación |
| `red-700` | `#B42318` | Solo alertas críticas y errores |
| `white` | `#FFFFFF` | Tarjetas, tablas y formularios |

**Qué significa cada color en los estados:** verde, normal o correcto; amarillo/ámbar, advertencia; rojo, crítico; azul, agua e información. Los neutros (crema, blanco y grafito) quedan para fondos, tarjetas y texto.

El degradado de marca (`--brand-gradient`) va de `leaf-500` a `avocado-600`. Se usa en acentos grandes (íconos activos, barras de avance), nunca detrás de texto pequeño.

En `apps/web/src/styles/tokens.css` los nombres de la paleta anterior (`forest-*`, `brand-*`, `mint-50`, `teal-*`) siguen existiendo, pero como alias de los nuevos, porque algunos estilos todavía los usan. El código nuevo usa los nombres de esta tabla o, mejor, los tokens semánticos (`--text`, `--surface`, `--primary`…).

### Contraste y accesibilidad

Contraste medido con la fórmula WCAG 2.x. Para texto normal se requiere al menos 4.5:1; para texto grande, 3:1.

| Combinación de texto/fondo | Contraste aproximado | Uso |
|---|---:|---|
| `graphite-900` sobre `cream-50` | 12.5:1 | Títulos y texto principal |
| `graphite-700` sobre `cream-50` | 8.2:1 | Texto secundario |
| `graphite-500` sobre `cream-100` | 5.1:1 | Texto de apoyo |
| `avocado-700` sobre `white` | 5.2:1 | Enlaces, etiquetas y acentos de texto |
| `white` sobre `avocado-700` | 5.2:1 | Texto del botón principal |
| `avocado-600` sobre `white` | 3.9:1 | Solo texto grande o elementos gráficos |
| `leaf-500` sobre `white` | 2.7:1 | Solo elementos gráficos |
| `water-700` sobre `water-100` | 4.9:1 | Avisos de información |
| `water-600` sobre `cream-50` | 4.3:1 | Solo gráficas e íconos |
| `graphite-900` sobre `corn-500` | 6.8:1 | Botón amarillo de la presentación |
| `#F3F2EC` sobre `#151714` | 16.1:1 | Texto en modo oscuro |
| `#142010` sobre `leaf-500` | 6.3:1 | Botón principal en modo oscuro |

`leaf-500`, `leaf-300`, `leaf-100`, `water-600` y `corn-500` son colores de acento, no colores para texto pequeño sobre fondos claros. No comunicar estados solo mediante color: acompañar cada estado con texto, ícono o patrón.

## 5. Tipografía

- **Inter** es la fuente principal para la aplicación, presentaciones y materiales digitales. Usar `Arial, sans-serif` como alternativa disponible.
- Pesos: 400 para párrafos y datos; 500 para controles y etiquetas; 600 para subtítulos; 700 para títulos y botones.
- Mantener el nombre escrito como **AvoNitor**: A y N en mayúscula, resto en minúscula.
- El wordmark ilustrado es una pieza gráfica; no usarlo como fuente de texto ni reconstruirlo con caracteres especiales.
- Evitar tipografías manuscritas, condensadas o decorativas en las pantallas de datos.

### Escala sugerida para interfaz

| Estilo | Tamaño | Peso | Interlineado |
|---|---:|---:|---:|
| Título de página | 32 px | 700 | 1.2 |
| Título de sección | 24 px | 600 | 1.3 |
| Título de tarjeta | 18 px | 600 | 1.35 |
| Texto de interfaz | 16 px | 400 | 1.5 |
| Texto auxiliar | 14 px | 400–500 | 1.4 |
| Dato destacado | 28–36 px | 700 | 1.1 |

No bajar de 14 px para textos auxiliares importantes. Permitir zoom del navegador y evitar recortar cifras o etiquetas.

## 6. Logo e íconos

### Variantes

Exportadas de `LogoV1.jpeg` con fondo transparente en `apps/web/src/assets/brand/` (el componente `Logo` de la web elige la variante):

- **Logo horizontal claro:** `logo-wordmark.webp`, para superficies claras (barra superior, inicio de sesión, pie).
- **Logo horizontal oscuro:** `logo-wordmark-dark.webp`, con las letras en `#EAF2DF`, para fondos verde noche y modo oscuro.
- **Logo con la línea:** `logo-full.webp` y `logo-full-dark.webp`, con «Monitoreo de cultivos y riego automatizado»; para portadas, presentaciones y el video.
- **Ícono:** `logo-icon.webp`, la A con la hoja; de él salen `favicon.png` (64 × 64) y `apple-touch-icon.png` (180 × 180, sobre `mint-50`) en `apps/web/public/`.

Mientras no haya una versión vectorial del logo, se usan estas exportaciones a doble resolución; no se redibuja a mano.

### Tamaños y espacio

- Logo horizontal: mínimo 160 px de ancho en pantalla y 32 mm en impresión.
- Ícono: mínimo 24 × 24 px en interfaz. En tamaños menores, usar una silueta simplificada.
- Favicon: usar PNG 32 × 32 px o 192 × 192 px según el destino.
- Dejar alrededor del logo un margen libre igual, como mínimo, a un cuarto del ancho del ícono.
- Para fondos con fotografía, colocar el logo en una superficie sólida con contraste suficiente.

### Construcción de íconos

Usar formas planas y geométricas con puntas suavizadas. Mantener un grosor de trazo uniforme dentro de cada set, evitar detalles muy pequeños y limitar cada ícono a una idea principal. Los íconos de datos deben compartir escala, alineación y estilo; preferir SVG para mantener nitidez.

## 7. Aplicación en la plataforma

### Estructura y superficies

- Usar `cream-50` como fondo de la aplicación y `white` para tarjetas, tablas y formularios.
- La barra de navegación de la consola es `graphite-900` en los dos modos; la página activa se marca con `leaf-100`.
- Usar bordes `line-200` finos y radios moderados. Evitar sombras fuertes; si hacen falta, que sean suaves y discretas.
- Mantener una cuadrícula consistente, espacios en múltiplos de 8 px y jerarquía clara entre título, resumen y detalle.

### Botones y controles

- **Primario:** fondo `avocado-700`, texto blanco; hover `avocado-800`.
- **Secundario:** fondo blanco, texto `graphite-900`, borde `line-200`.
- **Llamada a la acción de la presentación:** fondo `corn-500`, texto `graphite-900`.
- **Acento/enlace:** `avocado-700`; siempre con un indicador además del color, como subrayado o ícono.
- **Foco de teclado:** contorno visible de 2 px, separado del control por 2 px.
- **Deshabilitado:** reducir énfasis sin bajar la legibilidad del texto esencial.

### Datos, gráficas y estados

- Usar `avocado-700` para la serie principal y `water-600` para el agua. Las demás variables tienen su color (`--var-*` en los tokens). No asignar color distinto a cada serie sin una leyenda clara.
- Mantener ejes, unidades, rangos y periodos legibles. No depender únicamente del color para diferenciar series; añadir nombres, símbolos o estilos de línea.
- **Riego recomendado:** texto “Riego recomendado” con ícono de gota y una señal visual positiva.
- **Sin riego recomendado:** texto explícito e ícono distinto; no usar solo rojo/verde.
- **Alerta:** combinar etiqueta, descripción y acción disponible. Usar ámbar para advertencia y rojo solo para errores que requieren atención inmediata, conservando contraste AA.
- Las gráficas de sensores deben distinguir humedad del suelo, temperatura, humedad ambiental y luminosidad con etiquetas y unidades visibles.

### Modo oscuro

- Fondo general `#151714` (grafito casi negro); tarjetas `#1D201C` y `#242823`; texto principal `#F3F2EC`; texto secundario `#D6D4CB`.
- El verde (`leaf-500`, `#8DC46A`) queda como acento y botón principal; el agua va en `water-300`. Revisar cada color de gráfica sobre el fondo oscuro y mantener una leyenda.
- Para el banner/wordmark destinado a fondo negro, usar la variante de letras claras con detalles verdes y turquesas; no colocar el logo verde oscuro original sobre negro.
- **En la web:** el modo sigue al del sistema hasta que la persona elige uno con el botón ☀/☾ (barra de la presentación y menú de la cuenta en la app); la elección se recuerda en ese navegador. Al cambiar, la paleta nueva crece en un círculo desde el botón (View Transitions); sin esa función del navegador los colores se funden, y con «reducir movimiento» el cambio es inmediato. El modo vive en `<html data-theme>` (`apps/web/src/lib/theme.js`).

### Adaptación a pantallas

- En móvil, reorganizar tarjetas y tablas en una sola columna; conservar títulos, unidades y acciones esenciales.
- Permitir desplazamiento horizontal solo en tablas anchas, manteniendo identificadores y encabezados visibles.
- Los gráficos deben conservar etiquetas legibles; si hay poco espacio, simplificar marcas del eje antes de reducir el tamaño del texto.

## 8. Uso en otros materiales

- **CIAI Hub:** usar la portada en proporción 16:9. Mantener el logo dentro del área segura y evitar recortes del nombre.
- **Presentaciones:** fondo claro para contenido y datos; usar fondos oscuros en portadas o separadores, con texto claro y pocos elementos.
- **Repositorio:** usar SVG para encabezados y documentación; reservar PNG para lugares que no admitan SVG.
- **Fotografías:** pueden acompañar casos de cultivo, pero no sustituir los íconos ni reducir contraste.

## 9. Qué evitar

- No estirar, aplastar, inclinar ni recolorear el logo fuera de las variantes indicadas.
- No usar la variante verde oscura sobre fondo negro o verde noche.
- No añadir fondos fotográficos, madera, relieves, biseles, sombras fuertes o degradados al sistema de interfaz.
- No llenar las letras o los íconos con texturas detalladas en tamaños pequeños.
- No usar el aguacate como símbolo universal cuando el contenido corresponda a varios cultivos.
- No usar color como único indicador de riesgo, estado o recomendación.
- No alterar la escritura “AvoNitor” ni cambiar la tipografía de los logotipos.

## 10. Tokens CSS de referencia

La fuente de verdad es `apps/web/src/styles/tokens.css`. Resumen de la paleta base:

```css
:root {
  --color-avocado-800: #2F6A22;
  --color-avocado-700: #3D7A2C;
  --color-avocado-600: #4E8F3A;
  --color-leaf-500: #6BAF45;
  --color-leaf-300: #A6D07F;
  --color-leaf-100: #E4F1D8;
  --color-cream-50: #F7F5EE;
  --color-cream-100: #F1EFE7;
  --color-line-200: #E3DFD3;
  --color-graphite-900: #2E2E2E;
  --color-graphite-700: #4A4A45;
  --color-graphite-500: #66655E;
  --color-water-700: #276C86;
  --color-water-600: #2D7D9A;
  --color-water-100: #DCEDF3;
  --color-corn-500: #D9B44A;
  --color-white: #FFFFFF;
}
```

**Nota de implementación:** cargar Inter como fuente del proyecto cuando sea posible; si no está disponible, conservar la alternativa sans serif y revisar saltos de línea y anchos de botones.
