# Ingestor MQTT (`services/ingestor`)

Proceso en segundo plano y **única pasarela MQTT del sistema**
([ADR 0008](../../docs/arquitectura/decisiones/0008-ingestor-pasarela-mqtt.md)): la API y el
core no hablan con el broker. No expone HTTP: se escala y despliega aparte de la API.

- **Recibe** `avonitor/v1/+/+/telemetry`, `.../status` y `.../cmd/irrigation/ack`, valida cada
  mensaje contra [`contracts/`](../../contracts/README.md) y lo entrega al servicio del
  dominio en `avonitor-core` (telemetría, estado de nodos, confirmación de órdenes).
- **Publica** en `avonitor/v1/{farm}/{node}/cmd/irrigation` las órdenes de riego que la API
  registró en el core como `pending`, y con el ack actualiza su estado (o la marca vencida si
  no llega). Ver «Órdenes de riego» abajo.

Los tópicos están en `src/avonitor_ingestor/topics.py` (`SUBSCRIPTIONS`, `command_topic()`).

## Qué hace con cada mensaje

`handler.py` resuelve el nodo del tópico con `DeviceService.resolve_node` y entrega el mensaje
al core. No tiene reglas de negocio propias.

| Canal | Válido | No válido |
|---|---|---|
| `telemetry` | `TelemetryService.record_reading`. Un reenvío de QoS 1 no se guarda dos veces | `rejected_readings` con su motivo: `invalid_json`, `schema_mismatch`, `out_of_range`, `unknown_node` o `node_mismatch` |
| `status` | `DeviceService.update_status`. El Last Will solo cambia `online` | Solo queda en el log (no hay tabla de descartes de estado) |
| `cmd/irrigation/ack` | `IrrigationService.record_ack`: guarda el ack y cierra el riego (`completed`, `rejected` o `stopped_by_user`) con sus litros | Solo queda en el log: JSON inválido, sin `status`, orden desconocida o de otro nodo, nodo desconocido |

Un tópico con `{farm}` o `{node}` fuera del formato del contrato (`^[a-z0-9-]{3,40}$`) se
descarta y solo queda en el log.

**Lo que el contrato acepta pero la base no.** `telemetry.v2` no acota `seq`, `battery_v` ni
`rssi_dbm`, y `node-status.v1` no acota `firmware_version` ni `uptime_s`; las columnas sí
(BIGINT, NUMERIC(6,3), INTEGER, VARCHAR(50)). Los esquemas del core los revisan: una lectura
que no cabe va a `rejected_readings` como `out_of_range`, y un estado así se descarta con log.
NaN e Infinity no son JSON válido para el contrato (`schema_mismatch`). Los textos que salen del
mensaje malo (`field`, `schema_version`, `detail`) se guardan cortados al largo de su columna y
sin el carácter NUL. Si aun así la base rechaza una lectura (`DataError`, `IntegrityError`), se
descarta como `out_of_range` con el nombre del error: ningún dato de un nodo se pierde sin
descarte (RF-21).

**Validación.** `messages.py` escribe `telemetry.v2`, `node-status.v1` e `irrigation-command.v1` con Pydantic en modo
estricto, sin `jsonschema`. `tests/test_messages.py` compara esos modelos con
`contracts/schemas/`: si un contrato cambia, hay que cambiar `messages.py` en el mismo PR.

## Órdenes de riego

`main.py` corre dos tareas con la misma conexión: `receive` (los mensajes de los nodos) y
`dispatch`, que cada `IRRIGATION_DISPATCH_INTERVAL_S` (10 s por defecto) llama a
`dispatcher.due_messages`:

1. `IrrigationService.expire_unanswered` cierra con `expired` los `start` sin ningún ack pasado
   `ORDER_TIMEOUT` (2 min [PROVISIONAL]): sin enviar desde que se emitieron o sin respuesta
   desde que se enviaron.
2. `IrrigationService.claim_commands_to_send` toma las órdenes por enviar con un bloqueo de
   fila (`FOR UPDATE SKIP LOCKED`) y las marca `sent_at` **antes** de publicarlas: dos copias
   del ingestor no envían la misma, y si publicar falla la orden vence en vez de reenviarse.
3. Se publican como `irrigation-command.v1` (QoS 1, sin retener: una orden retenida le llegaría
   al nodo en cada reconexión).

Es el sondeo del ADR 0008 (opción 1), propuesto en el PR para que lo apruebe la coordinación.
Si una de las dos tareas pierde el broker, la otra se cancela y el ingestor se reconecta.

## Alertas

Las alertas de lecturas que cruzan una regla de `alert_rules` (RF-12) se revisan al guardar
cada lectura: `handler.py` llama a `AlertService.raise_for_reading` (`alerting.py`) solo si la
guardó él (el otro ingestor ve el mismo mensaje como duplicado). Así aparecen en la web en
≤ 10 s (RNF-04; la web refresca cada 5 s). Si la base falla en ese momento, la lectura ya quedó
guardada: se registra el error y la revisión periódica crea la alerta.

`main.py` corre una tercera tarea, `watch_alerts`, que cada `ALERT_CHECK_INTERVAL_S` (60 s por
defecto) llama a `AlertService.raise_due` del core. Crea, sin repetirlas, las alertas de nodo
desconectado (el Last Will, con 3 min de gracia) o sin datos por más de 10 min, de riego que
terminó mal (vencido, rechazado o cortado por seguridad), de hallazgos del detector y, como
respaldo, las de umbral. Corre aquí porque estas condiciones nacen en el ingestor; las reglas y
los textos son del core (`domains/alerts/rules.py`). No usa el broker: si la base falla, lo
registra y sigue.

**Por qué no cada pocos segundos:** el ingestor corre en los dos servidores y cada vuelta son
consultas a Supabase, que cobra el tráfico de salida. Con 2 s (órdenes) y 3 s (alertas) se
gastaron 6,49 GB en un periodo con cuota de 5 GB, con menos de 6 MB de datos.

## Si la base o el broker se caen

aiomqtt confirma cada mensaje QoS 1 al broker apenas lo recibe, antes de guardarlo. Por eso el
ingestor no descarta un mensaje cuando falla la base:

- **Base caída** (`OperationalError`, `InterfaceError`, pool sin conexiones o conexión
  invalidada): `retry.keep_trying` reintenta **el mismo mensaje** con espera exponencial
  (1 s, 2 s, 4 s… hasta 60 s) mientras la base no responda, sin tumbar el proceso. Los mensajes
  que siguen llegando esperan en la cola de aiomqtt, en memoria, y se guardan en orden cuando
  la base vuelve.
- **Error de los datos** (cualquier otro): no se reintenta; el mensaje va a
  `rejected_readings` con su motivo (o al log, si es un estado).
- **Broker caído o ingestor reconectando:** el cliente usa sesión persistente
  (`clean_session=False`, MQTT 3.1.1) con un id fijo, `MQTT_CLIENT_ID` (por defecto
  `avonitor-ingestor`). El broker guarda los mensajes QoS 1 de sus suscripciones mientras está
  desconectado y los entrega al volver. Cada instancia necesita un id distinto: dos clientes con
  el mismo id se desconectan entre sí.

Lo que no cubre: si el proceso muere mientras espera a la base, se pierde lo que ya estaba en
la cola en memoria (aiomqtt 2.5 no permite confirmar el mensaje después de guardarlo). El
broker guarda la sesión solo mientras corre: el `mosquitto.conf` de desarrollo tiene
`persistence false`, y Mosquitto encola por defecto hasta 1000 mensajes por sesión
(`max_queued_messages`).

## En producción: broker gestionado con TLS

En los servidores del CIAI el broker es un servicio gestionado con TLS en el 8883
([ADR 0011](../../docs/arquitectura/decisiones/0011-broker-mqtt-gestionado.md)). El `.env` del
servidor lleva `MQTT_HOST` del proveedor, `MQTT_PORT=8883`, `MQTT_TLS=true` y el usuario y la
contraseña del ingestor. El certificado se verifica siempre con las CA del sistema, y no hay
opción para saltarse esa verificación.

Corre un ingestor en cada servidor, cada uno con su `MQTT_CLIENT_ID`
(`avonitor-ingestor-nodo 1` y `avonitor-ingestor-nodo 2`). Los dos reciben cada mensaje, y la
base deja pasar uno solo: la lectura repetida choca con `uq_telemetry_readings_message`, cada
orden la envía el ingestor que la toma primero (`SKIP LOCKED`) y las alertas abiertas son
únicas por nodo.

## Salud

No expone HTTP. Mientras está conectado al broker, escribe un latido en
`/tmp/avonitor-ingestor.alive` cada 10 s, y el `HEALTHCHECK` de la imagen
(`python -m avonitor_ingestor.health`) lo da por sano si el último latido tiene menos de 30 s.
Sin broker, las tareas se cancelan, el latido se detiene y Docker marca el contenedor como
`unhealthy`.

## Correrlo en local

Necesita el broker y la base con las migraciones aplicadas (`packages/core`). Lee `MQTT_HOST`,
`MQTT_PORT`, `MQTT_USERNAME`, `MQTT_PASSWORD`, `MQTT_TLS`, `MQTT_CLIENT_ID`, `IRRIGATION_DISPATCH_INTERVAL_S`, `ALERT_CHECK_INTERVAL_S` y `DATABASE_URL` del `.env`
de la raíz. En Windows usa el bucle de eventos de selectores, porque aiomqtt no funciona con el
que trae Python por defecto.

```bash
uv run --package avonitor-ingestor avonitor-ingestor
```
