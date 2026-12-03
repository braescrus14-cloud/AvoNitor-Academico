# Tópicos MQTT

Formato: `avonitor/v1/{farm_id}/{node_id}/{canal}`

Del lado del servidor, el único que habla con el broker es `services/ingestor`
([ADR 0008](../docs/arquitectura/decisiones/0008-ingestor-pasarela-mqtt.md)): la API registra
las órdenes en el core y el ingestor las publica.

| Tópico | Publica | Se suscribe | QoS | Retenido | Esquema |
|---|---|---|---|---|---|
| `avonitor/v1/{farm}/{node}/telemetry` | Nodo | Ingestor | 1 | No | `telemetry.v2.json` |
| `avonitor/v1/{farm}/{node}/status` | Nodo (y LWT) | Ingestor | 1 | Sí | `node-status.v1.json` |
| `avonitor/v1/{farm}/{node}/cmd/irrigation` | Ingestor | Nodo | 1 | No | `irrigation-command.v1.json` |
| `avonitor/v1/{farm}/{node}/cmd/irrigation/ack` | Nodo | Ingestor | 1 | No | `irrigation-command.v1.json` (con `status`) |

- El `v1` del tópico es la versión del **esquema de tópicos**, no la del mensaje: la telemetría
  pasa a `telemetry.v2` sin cambiar el tópico. El receptor distingue la versión por el campo
  `schema` del mensaje (`telemetry.v2`; `telemetry.v1` está obsoleta y no la publica ningún nodo).
- `farm_id` y `node_id` en minúsculas y con guiones: `finca-uts`, `nodo-01`.
- El nodo registra un *Last Will* en `status` con `{"online": false}` para que el ingestor
  sepa cuándo se desconecta.
- Por seguridad, un nodo **siempre** corta el riego al cumplir `duration_s`, aunque
  no reciba la orden de apagado.
- Canales futuros (plagas, enfermedades, cámaras) se agregan como nuevos `{canal}`
  sin tocar los existentes, por ejemplo `.../images` o `.../trap-count`.
