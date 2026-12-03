# Visión general de la arquitectura

AvoNitor está dividido en componentes con **una sola responsabilidad cada uno**, para que
cada integrante trabaje en su parte sin pisar a los demás y cada pieza pueda desplegarse
en un servidor distinto cuando el proyecto crezca.

```
                         ┌──────────────────────┐
  ESP32 (firmware/) ◄─►  │  Broker MQTT          │
     sensores, relé      │  (gestionado, TLS)    │
                         └──────────┬───────────┘
                                    │ ▼ telemetría, estado, acks · ▲ órdenes de riego
                         ┌──────────▼───────────┐
                         │ services/ingestor     │  proceso en segundo plano
                         └──────────┬───────────┘
                                    │ llama a los servicios del núcleo
   apps/web  ── HTTP ──► ┌──────────▼───────────┐       ┌──────────────────────┐
   (React)               │ services/api (FastAPI)│       │ services/inference    │
                         │   capa HTTP delgada   │       │ modelos de ml/         │
                         └──────────┬───────────┘       └──────────▲───────────┘
                                    │                              │ HTTP interno
                         ┌──────────▼──────────────────────────────┴┐
                         │ packages/core (avonitor_core)             │
                         │ dominios · reglas de negocio · persistencia│
                         └──────────┬───────────────────────────────┘
                                    │
                         ┌──────────▼───────────┐
                         │ PostgreSQL (Supabase) │
                         └──────────────────────┘
```

## Componentes

| Carpeta | Qué es | Lenguaje | Se despliega como |
|---|---|---|---|
| `apps/web` | Interfaz web (panel, gráficas, alertas, control) | JavaScript (React) | Contenedor Docker con nginx en los servidores del CIAI ([despliegue](../despliegue/README.md)) |
| `services/api` | API REST: autenticación, validación, respuestas | Python (FastAPI) | Contenedor |
| `packages/core` | **Lógica de negocio**: dominios, reglas, BD, migraciones | Python | Librería dentro de api e ingestor |
| `services/ingestor` | Única pasarela MQTT: recibe telemetría, estado y acks; publica las órdenes | Python | Contenedor (proceso continuo) |
| `services/inference` | Sirve los modelos de IA entrenados | Python | Contenedor (con GPU a futuro) |
| `ml/` | Entrenamiento y evaluación de modelos | Python | No se despliega: produce artefactos |
| `firmware/` | Código de los nodos ESP32 | C++ (Arduino sobre ESP32) | Se graba en el dispositivo |
| `contracts/` | Formato de mensajes MQTT (JSON Schema) | JSON | Referencia compartida |
| `infra/` | Compose de la aplicación y del broker (la BD es externa) | Docker Compose | Local / servidor |

## Fronteras (lo que NO se puede hacer)

1. **La web solo habla con la API.** Nunca con la BD, el broker ni la inferencia.
2. **La API no tiene reglas de negocio.** Recibe, valida y llama a `avonitor_core`.
3. **El núcleo no conoce HTTP ni MQTT.** Así lo reutilizan la API, el ingestor y las tareas.
4. **Solo el ingestor habla con el broker.** La API registra una orden de riego en el núcleo
   y el ingestor la publica y actualiza su estado con el ack del nodo
   ([ADR 0008](decisiones/0008-ingestor-pasarela-mqtt.md)).
5. **Nadie fuera del núcleo toca la base de datos.**
6. **Los modelos se entrenan en `ml/` y se sirven en `services/inference`.** El núcleo
   los consulta por HTTP; no carga modelos.
7. **Los dispositivos solo hablan MQTT** y según `contracts/`.

## Cómo crece

- **Nuevo dominio** (plagas, enfermedades, fertilización): nuevo paquete en
  `packages/core/.../domains/`, su router en la API y su feature en la web.
  Ver [dominios.md](dominios.md).
- **Nuevo tipo de dispositivo** (cámara, trampa): nueva carpeta en `firmware/` y nuevos
  canales MQTT en `contracts/`.
- **Nuevo modelo de IA:** nueva tarea en `ml/src/avonitor_ml/tasks/` y nuevo endpoint en
  `services/inference`.
- **Más carga:** cada servicio escala por separado (más réplicas de la API, ingestor
  dedicado, inferencia con GPU). Si un dominio crece mucho, su paquete puede pasar a ser
  un servicio propio sin reescribir los demás.
