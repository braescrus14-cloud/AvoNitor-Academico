# Cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/). Se actualiza
en cada merge a `main`. Las integraciones anteriores a `main` (hasta el #142) no quedaron
registradas aquí: están en el historial de git y en los PR.

## [Sin publicar]

## 2026-11-23 · `staging` → `main` (#143-#225)

### Agregado
- **Levantamiento de la finca** ([ADR 0012](docs/arquitectura/decisiones/0012-levantamiento-y-geometria-de-la-finca.md),
  en propuesta): tabla `farm_features` con RLS, validación y medidas de la geometría en el core
  (área, largo, qué se sale del lindero), rutas `/farms/{farm_id}/features` solo para `admin`,
  pantalla Sistema › Levantamiento con el GPS del celular, plano, cola sin conexión y
  corrección de lo marcado, y el mapa 3D dibujado con lo levantado (#205, #210-#216, #219-#221).
- **Agua y bombas:** dominio `water` con bombas, su fuente y el agua que queda; rutas y pantalla
  en Riego (#167-#170, #183).
- **Administración:** alta y edición de fincas, lotes, nodos y usuarios desde la API y desde
  Sistema › Fincas y nodos y Usuarios; borrado de lotes sin nodos ni lecturas (#143, #153-#155,
  #182, #190, #191, #197, #198, #209, #218).
- **Kit del nodo:** catálogo de componentes y kit de cada nodo, en Nodos, la ficha del nodo y
  Sistema › Sensores (#164-#166, #177-#179).
- **Alertas:** reglas de umbral que se ven y se ajustan, bandeja con filtros y la hora en que la
  web mostró cada alerta (V5) (#149-#151, #171, #186, #203).
- **Clima:** pronóstico hora por hora y la lluvia y la ET0 que recibe el modelo, en Sistema ›
  Servicio climático; los pronósticos de más de 90 días se borran (#148, #180, #192, #199, #200).
- **Datos:** histórico con varias variables, comparación de nodos y puntos de 5 min hasta 6 h;
  descargas en CSV del dataset horario de un nodo y del resumen de un reporte (#173, #194, #196,
  #202, #206-#208, #217).
- **Hardware y ML:** puente serie para usar un ESP32 por USB como nodo y modo recolección del
  firmware (`pio run -e collector`) con los scripts de `ml/` que registran sus lecturas (#185,
  #204).
- [ADR 0013](docs/arquitectura/decisiones/0013-ml-supervisor-de-los-datos.md), en propuesta: el ML
  valida y prioriza los datos sin reemplazar las reglas fijas (#205).

### Cambiado
- Rediseño de la consola, Análisis, Riego, Reportes, pH, Usuarios y la navegación: todas las
  pestañas a la vista, gráficas de 24 h grandes con cursor compartido y secciones de gráficas en
  vivo en las páginas (#147, #152, #160, #165, #172, #174-#176, #181, #187-#189, #195).

### Corregido
- Cada pantalla muestra solo la finca que se ve (#156).
- Mapa 3D: alumbrado de noche, etiquetas que no se tapan y que se quitan sin el aviso de React
  (#144, #157, #222).
- Textos y gráficas: decimales con coma, histórico que corta las líneas sin lecturas, alertas y
  sensores legibles en celular (#145, #146, #158, #159, #161-#163, #184, #193).
- Precisión del GPS con más de dos decimales (500), corrección de una sola coordenada del nodo
  (422), lo pendiente del levantamiento que se perdía con 401 o 5xx y el parpadeo de las gráficas
  en vivo (#223).
- El histórico ya no pide a la API la gráfica del pH, que respondía 422; el pH se ve en Registro
  de pH (#224).
- Documentación al día con el código: rutas y permisos de la API, modelo de datos, estado de
  cada requisito, guías de prueba, ML (modelo entrenado solo con datos simulados) y firmware
  (todavía no publica `telemetry.v2`) (#225).

### Seguridad
- Las descargas CSV ponen un apóstrofo delante de los textos que una hoja de cálculo ejecutaría
  como fórmula (#223).
- `Permissions-Policy` permite la geolocalización solo al propio sitio, para el levantamiento, y
  la política de datos lo incluye (`LEGAL_VERSION` 2026-11-23) (#214).

## Inicio

### Agregado
- Estructura inicial del monorepo: web, API, núcleo, ingestor, inferencia, ML, firmware,
  contratos, infraestructura y documentación.
