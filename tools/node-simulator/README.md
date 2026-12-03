# Simulador de nodos

Publica en el broker MQTT lo mismo que un nodo ESP32: `telemetry.v2` y `node-status.v1`
(`contracts/schemas/`), con Last Will en `status`, y responde las órdenes de riego
(`irrigation-command.v1`). Sirve para probar el ingestor, el core y la
web sin placa. No es parte del sistema en producción y ningún servicio lo importa.

## Uso

Con el broker arriba (`docker compose -f infra/compose.yaml --env-file .env up -d mqtt`):

```bash
uv run --package avonitor-node-simulator avonitor-node-simulator \
    --nodes nodo-01,nodo-02 --interval-s 5 --loss-pct 2 --disconnect nodo-02:90
```

| Opción | Por defecto | Qué hace |
|---|---|---|
| `--farm` | `finca-uts` | `{farm}` del tópico |
| `--nodes` | `nodo-01` | Nodos separados por coma; cada uno con su propia conexión |
| `--interval-s` | `5` | Segundos entre lecturas (el firmware usa 60) |
| `--loss-pct` | `2` | Porcentaje de lecturas que «se pierden»: consumen su `seq` y no se publican |
| `--disconnect nodo:segundos` | — | El nodo publica `online=false` (como el Last Will) y se detiene. Se puede repetir |
| `--count` | sin límite | Lecturas por nodo y termina |
| `--seed` | aleatoria | Misma semilla, mismos valores |
| `--host`, `--port`, `--username`, `--password` | `MQTT_*` del entorno | Broker |

Para que el ingestor guarde las lecturas, la finca y los nodos tienen que estar registrados en
la base; si no, quedan en `rejected_readings` como `unknown_node`.

## Puente con un ESP32 por USB

`avonitor-node-bridge` publica las lecturas **reales** de una placa conectada por USB como si
fuera un nodo con Wi-Fi. La placa corre el firmware en modo recolección, que imprime una línea
`R,seq,uptime_ms,soil_adc_raw,soil_moisture_pct,air_temperature_c,air_humidity_pct,light_detected`
cada 5 s. El puente la convierte en `telemetry.v2` (con el `seq` de la placa) y publica
`node-status.v1` con Last Will. Sirve para probar el ingestor, el core y el modelo de riego con
datos reales sin flashear el firmware con Wi-Fi ni escribir credenciales en la placa.

```bash
uv run --package avonitor-node-simulator avonitor-node-bridge \
    --port COM3 --farm finca-uts --node nodo-esp32
```

| Opción | Por defecto | Qué hace |
|---|---|---|
| `--port` | — | Puerto serie de la placa (`COM3`, `/dev/ttyUSB0`) |
| `--baud` | `115200` | Velocidad del firmware de recolección |
| `--farm`, `--node` | — | Tópico; la finca y el nodo tienen que estar registrados en la base |
| `--status-every` | `12` | Cada cuántas lecturas reenvía el estado (con `uptime_s` de la placa) |
| `--host`, `--port-mqtt`, `--username`, `--password` | `MQTT_*` del entorno | Broker |

Un valor que el sensor no pudo leer (`nan`) o fuera del rango del contrato no se envía; el resto
de la lectura sí. **No acciona el relé:** el firmware de recolección no recibe órdenes, así que
las órdenes de riego no tienen ack y vencen en el core.

## Qué publica

- **Telemetría:** humedad del suelo que baja de a poco, con el ADC crudo según la calibración del
  firmware v1.5. Temperatura y humedad del aire siguen una curva diaria de ejemplo en hora de
  Colombia, `light_detected` es verdadero de 6 a 18 h, y lleva dos sensores de suelo en `sensors`
  y el `rssi_dbm`. Sin lux: el BH1750 salió en `telemetry.v2`.
- **Estado:** `online=true` con versión, `uptime_s` y `valve_open` al conectar y cada vez que
  la válvula cambia (retenido, como el nodo real).
- **Órdenes de riego:** se suscribe a `.../cmd/irrigation` y responde en `.../cmd/irrigation/ack`
  con las salvaguardas del firmware: `start` → `accepted` y abre la válvula; al cumplir
  `duration_s` la cierra y manda `completed`, aunque no llegue un `stop`; un segundo `start`
  mientras riega → `rejected` con `busy`; `stop` → cierra y manda `completed`. Una orden que no
  cumple el contrato se ignora (y vence en el core). Con la válvula abierta, la humedad del
  suelo sube 2 % por minuto (valor de ejemplo).

Los valores son de ejemplo para ver datos en movimiento, no climatología de la finca.

## Pruebas

`tests/test_node.py` comprueba contra `contracts/schemas/` que un día de lecturas y los dos
estados cumplen el contrato, que una lectura perdida deja el hueco en `seq` y que el ADC
coincide con la calibración. Corren con `uv run pytest` desde la raíz y no necesitan broker.
