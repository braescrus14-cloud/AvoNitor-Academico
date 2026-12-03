# 0008 · El ingestor es la única pasarela MQTT

**Estado:** aceptada · 2026-11-14 · precisa el [ADR 0003](0003-separacion-de-servicios.md)

## Contexto
El ADR 0003 dice que el ingestor es la «capa MQTT sobre el núcleo», pero los documentos no
coincidían en quién habla con el broker:

- [`contracts/mqtt-topics.md`](../../../contracts/mqtt-topics.md) ponía a la **API** como la
  que se suscribe a `telemetry`, `status` y `cmd/irrigation/ack`, y la que publica
  `cmd/irrigation`.
- [`docs/diseno/datos-api.md`](../../diseno/datos-api.md) decía que la API publica la orden de
  riego al recibir `POST /irrigation/nodes/{node_id}/commands`.
- [`vision-general.md`](../vision-general.md) y el README del ingestor decían que el ingestor
  recibe la telemetría **y envía las órdenes**.
- [`AGENTS.md`](../../../AGENTS.md) no le da MQTT a la API: solo valida, autoriza y llama al
  core.

Si la API también abriera una conexión al broker, habría dos clientes MQTT con credenciales,
reconexión y salvaguardas que mantener, y la API dejaría de ser una capa HTTP delgada.

## Decisión
- **`services/ingestor` es el único componente del backend que habla MQTT.** Se suscribe a
  `avonitor/v1/+/+/telemetry`, `avonitor/v1/+/+/status` y
  `avonitor/v1/+/+/cmd/irrigation/ack`, y publica las órdenes en
  `avonitor/v1/{farm}/{node}/cmd/irrigation`.
- **La API y el core no importan `aiomqtt` ni hablan con el broker.** Una orden de riego
  pedida por HTTP se registra en el core (dominio `irrigation`) con estado `pending`; la API
  responde `202` con esa orden.
- **El ingestor envía la orden y lleva su estado:** la publica en el broker y, con el ack del
  nodo, la pasa a `accepted`, `rejected` o `completed` llamando al servicio del core. Si el
  ack no llega a tiempo, la marca vencida. `pending` y el estado de vencida son internos del
  core; el contrato MQTT solo tiene los estados que reporta el nodo.
- **[PROPUESTO] Cómo se entera el ingestor de las órdenes pendientes.** Opciones:
  1. Sondear cada pocos segundos las órdenes `pending` a través del servicio del core.
     Simple y sin infraestructura nueva; agrega hasta un intervalo de retraso.
  2. `LISTEN/NOTIFY` de PostgreSQL: el core avisa al registrar la orden y el ingestor la
     envía al instante. Exige una conexión dedicada y un respaldo por si se pierde un aviso.

  Lo cierra la tarjeta de integración del riego, junto con el plazo para dar una orden por
  vencida.

  **Cierre propuesto en el PR de la integración del riego (2026-11-21), pendiente de que lo
  apruebe la coordinación:** opción 1. El ingestor sondea el core cada pocos segundos; la
  orden se toma con un bloqueo de fila (`FOR UPDATE SKIP LOCKED`) y se marca `sent_at`
  **antes** de publicarla, así dos copias del ingestor no envían la misma y una publicación
  fallida vence en vez de reenviarse sin control. El plazo es `ORDER_TIMEOUT` = 2 min
  [PROVISIONAL] sin enviar desde `issued_at` o sin ack desde `sent_at`; entonces el `start`
  se cierra con `end_reason = expired`. `LISTEN/NOTIFY` queda para cuando el retraso del
  sondeo importe.

## Consecuencias
- La API escala en réplicas sin abrir conexiones al broker; las credenciales MQTT solo las
  tiene el ingestor (y los nodos).
- Una orden queda registrada aunque el broker o el ingestor estén caídos; se envía cuando
  vuelvan, y si pasa el plazo queda vencida en vez de perderse en silencio.
- Con dos copias del ingestor, las dos podrían enviar la misma orden: hace falta tomar cada
  orden de forma exclusiva (por ejemplo, un bloqueo de fila al pasarla a enviada), igual que
  la telemetría necesita suscripción compartida o guardado idempotente
  ([despliegue](../../despliegue/README.md)).
- `contracts/mqtt-topics.md`, `docs/diseno/datos-api.md`, `vision-general.md`, el README del
  ingestor y `AGENTS.md` se corrigen para decir lo mismo.
