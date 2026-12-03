# 0003 · Separar web, API, núcleo, ingestor e inferencia

**Estado:** aceptada · 2026-09-24

## Contexto
Se quiere desplegar a futuro cada parte en servidores distintos y agregar dominios nuevos
(plagas, enfermedades) sin reescribir lo existente.

## Decisión
- `packages/core`: toda la lógica de negocio y la persistencia, sin HTTP ni MQTT.
- `services/api`: capa HTTP delgada sobre el núcleo.
- `services/ingestor`: capa MQTT sobre el núcleo (la única; ver [ADR 0008](0008-ingestor-pasarela-mqtt.md)).
- `services/inference`: modelos de IA detrás de HTTP interno.
- `apps/web`: frontend estático que solo consume la API.

## Consecuencias
- Una regla de negocio se escribe una sola vez y la usan la API y el ingestor.
- Cada servicio tiene su propio `Dockerfile` y escala por separado.
- Hay un salto de red extra hacia la inferencia; es aceptable a cambio de aislar sus
  dependencias pesadas.
