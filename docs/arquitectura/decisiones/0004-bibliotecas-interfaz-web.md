# 0004 · Bibliotecas de interfaz para la web

**Estado:** propuesta · 2026-10-07 (pendiente de aprobación de la coordinación)

## Contexto
La primera maqueta de `apps/web` usaba solo React, CSS propio e íconos SVG dibujados a
mano. Para la renovación visual se necesitan íconos consistentes en toda la app,
animaciones que expliquen los cambios de estado (válvula abierta, alerta resuelta, cambio
de pantalla), avisos breves que confirmen las acciones y la tipografía de la guía visual
(Inter) sin depender de servidores externos en el campo.

## Decisión

| Necesidad | Elección | Por qué | Descartado |
|---|---|---|---|
| Íconos | **lucide-react** | Trazo uniforme como pide la guía (sección 6), se importan uno a uno (solo pesa lo que se usa) | Mantener SVG propios: cada ícono nuevo había que dibujarlo |
| Animaciones | **motion** (`motion/react`) | Transiciones de diseño (`layoutId`), entrada y salida de listas y respeto de `prefers-reduced-motion` | Solo CSS: no anima elementos que salen del DOM ni cambios de posición |
| Avisos | **sonner** | Avisos accesibles (`aria-live`), sin configuración, ~10 kB | Escribir un sistema de avisos propio |
| Tipografía | **@fontsource-variable/inter** y **@fontsource-variable/bricolage-grotesque** | Fuentes autoalojadas: funcionan sin Google Fonts y con señal débil | Cargar desde Google Fonts |

No se adopta un framework de CSS (Tailwind) ni una biblioteca completa de componentes: el
proyecto ya tiene tokens propios (`styles/tokens.css`) que salen de la guía visual, y
cambiarlos por otro sistema sería reescribir todo el estilo sin ganancia clara.

## Consecuencias
- Bricolage Grotesque se usa solo en títulos y cifras grandes; el resto sigue en Inter,
  como pide la guía. Si se aprueba, hay que agregarla a `docs/marca/guia-visual.md`.
- `motion` suma ~90 kB al paquete inicial; para compensarlo, las pantallas secundarias se
  cargan de forma diferida.
- Las cuatro bibliotecas son compatibles con React 19 y no requieren cambios en la API.
