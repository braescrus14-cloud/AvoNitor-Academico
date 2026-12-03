# 0005 · Actualización en vivo de la web

**Estado:** propuesta · 2026-10-19 (pendiente de aprobación de la coordinación)

## Contexto
El FDC (F-DC-124) fija como criterio de validación que una alerta llegue al usuario en
máximo 10 s, y pide que el agricultor vea el estado del cultivo y del riego mientras
pasa. La web consultaba las alertas cada 60 s y el resto de datos solo al abrir cada
pantalla, así que esa meta no se podía cumplir y la interfaz parecía estática: una
válvula abierta o un nodo que se caía no se notaban hasta recargar.

## Decisión
La web se actualiza **consultando la API cada 5 s** (`LIVE_REFRESH_MS` en
`apps/web/src/lib/live.js`) con TanStack Query, que ya está en el proyecto:

- Se repiten las consultas de estado: nodos, alertas, recomendaciones, riego, análisis
  y salud de sensores. TanStack Query pausa las consultas con la pestaña oculta.
- Para las lecturas se agrega `GET /telemetry/recent` con un parámetro `after`: la web
  pide solo lo nuevo y lo une en el cliente, en vez de descargar la ventana completa.
- La API agrega dos campos calculados por el core para que la web no los deduzca:
  `active_command.water_volume_l` (litros del riego en curso) y `next_run_at` (próximo
  análisis programado).

Con 5 s, una alerta tarda como máximo un ciclo en verse: cabe en la meta de 10 s
contando el viaje nodo → broker → ingestor → base de datos.

Descartado por ahora:
- **WebSocket o Server-Sent Events:** dan menos latencia y menos peticiones, pero suman
  una conexión persistente que hay que autenticar, reconectar y escalar, y obligan a
  cambiar `services/api`. Se reconsidera si el número de usuarios o de nodos hace que
  las consultas cada 5 s pesen en la API; la web solo tendría que cambiar sus hooks.
- **Publicar MQTT directo al navegador:** rompe la regla de capas (la web no habla con
  MQTT) y expone el broker.

## Consecuencias
- Cada usuario con la app abierta hace del orden de 6–8 peticiones cada 5 s. Las
  consultas deben ser baratas (índices por `node_id` y `ts`) y `GET /telemetry/recent`
  debe responder en milisegundos.
- En datos móviles el consumo es bajo porque las respuestas son pequeñas y la pestaña
  oculta no consulta.
- El simulador de `apps/web` (`mockLive.js`) reproduce el comportamiento en vivo para
  revisar las pantallas sin backend; su intervalo de 5 s es de la maqueta, no del
  firmware (que lee cada 60 s).
- Los nuevos campos y el endpoint quedan en `docs/diseno/datos-api.md` como propuesta
  para backend.
