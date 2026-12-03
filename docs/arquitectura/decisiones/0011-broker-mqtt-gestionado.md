# 0011 · Broker MQTT gestionado con TLS en el despliegue

**Estado:** aceptada · 2026-11-21 · cierra [DEC-005](../../requisitos.md#decisiones-tomadas)

## Contexto
Los nodos le hablan al backend por MQTT (DEC-002, [ADR 0008](0008-ingestor-pasarela-mqtt.md)).
En los servidores del CIAI nada se publica con un puerto abierto: todo sale por **Cloudflare
Tunnel**, que publica HTTP pero no MQTT por TCP (1883 u 8883)
([despliegue](../../despliegue/README.md)). Faltaba decidir cómo llegan los nodos al broker
en producción.

El firmware ya habla **MQTT sobre TLS en el puerto 8883**, con usuario y contraseña de la
NVS (`firmware/sensor-node/src/net/mqtt_link.cpp`). No habla MQTT sobre WebSocket: el enlace
usa 256dpi/MQTT sobre un `WiFiClient` o un `WiFiClientSecure`. Hasta ahora el TLS no
conecta porque falta cargar el certificado de la CA, y el código se niega a usar
`setInsecure()`.

| Opción | A favor | En contra |
|---|---|---|
| **Broker gestionado en la nube, MQTT sobre TLS (8883)** | Los nodos y el ingestor salen hacia él; los servidores no abren nada. El firmware ya lo soporta: solo falta cargar el CA. Sin servidor propio que mantener | Depende de un tercero y de los límites de su plan gratis. Las lecturas y órdenes pasan por él |
| Mosquitto en los servidores del CIAI, como `wss://` por el túnel | Todo queda en el CIAI | Hay que reescribir el enlace MQTT del firmware con una biblioteca WebSocket, que usa más RAM en el ESP32. Cada mensaje cuenta en la cuota de Cloudflare Workers de la cuenta. Con dos servidores habría dos brokers que sincronizar |
| Mosquitto con TLS en un servidor propio con IP pública | Control total, sin cambios de firmware | Hay que pagar, asegurar y vigilar ese servidor, fuera del estándar del CIAI |

## Decisión
- En producción el broker es un **servicio MQTT gestionado** con **MQTT 3.1.1 sobre TLS en
  el puerto 8883** y un certificado de una CA pública. Los nodos y los dos ingestores se
  conectan hacia afuera; ningún servidor del CIAI publica un puerto MQTT.
- El proveedor se elige con estos requisitos, y si deja de cumplirlos se cambia sin tocar el
  código (solo `.env` y el portal de cada nodo):
  - TLS con CA pública; nunca un puerto sin cifrar abierto a internet.
  - **Una credencial por nodo** y una por cada ingestor, sin usuarios anónimos.
  - **Permisos por tópico:** un nodo solo publica en `avonitor/v1/{su finca}/{su nodo}/`
    (`telemetry`, `status` y `cmd/irrigation/ack`) y solo se suscribe a su
    `cmd/irrigation`. El ingestor lee y escribe `avonitor/v1/#`.
  - QoS 1, mensajes retenidos y *Last Will* (`status`, [`mqtt-topics.md`](../../../contracts/mqtt-topics.md)),
    y sesiones persistentes (`clean_session=False`).
  - Conexiones simultáneas para todos los nodos más los dos ingestores.

  HiveMQ Cloud y EMQX Cloud (Serverless) tienen planes gratis con TLS en 8883. Que su plan
  gratis permita permisos por tópico está [POR CONFIRMAR] al crear la cuenta: se usa el
  primero que cumpla todos los requisitos de la lista.
- **Un ingestor en cada servidor**, cada uno con su `MQTT_CLIENT_ID` (por ejemplo
  `avonitor-ingestor-nodo 1` y `avonitor-ingestor-nodo 2`), porque dos clientes con el mismo
  id se desconectan entre sí. Los dos reciben cada mensaje y la base resuelve los repetidos:
  la lectura repetida choca con `uq_telemetry_readings_message`, cada orden la toma un solo
  ingestor (`SKIP LOCKED`) y las alertas abiertas son únicas por nodo. Así, si un servidor
  se cae, el otro sigue recibiendo sin perder mensajes.
- El ingestor se conecta con TLS cuando `MQTT_TLS=true` y verifica el certificado con las CA
  del sistema. Nunca se desactiva la verificación.
- El nodo carga el certificado de la CA desde el portal de configuración y lo guarda en la
  NVS, igual que el Wi-Fi y la contraseña MQTT. Nunca va en el código ni en el repositorio.
- El Mosquitto anónimo de `infra/compose.yaml` y de `infra/local/` queda **solo para
  desarrollo** en la red local y nunca se publica.

## Consecuencias
- Cierra DEC-005. El despliegue en los servidores del CIAI no lleva el servicio `mqtt`: el
  broker queda fuera, como la base de datos ([ADR 0009](0009-base-de-datos-supabase.md)).
- Por el broker pasan solo los mensajes de `contracts/`: lecturas de sensores, estado del
  nodo y órdenes de riego, sin nombres, correos ni datos de cuentas. Aun así es un encargado
  más del tratamiento, y la política de privacidad lo nombra.
- Las credenciales del broker van en el `.env` del servidor (ingestor) y en el portal de cada
  nodo. Una credencial filtrada se rota en el proveedor. Como cada nodo tiene la suya, se
  revoca solo la de ese nodo.
- Si el broker gestionado se cae, los nodos no reciben órdenes. Eso ya está cubierto: el
  relé se apaga solo al cumplir `duration_s` o al perder la conexión (salvaguardas del
  riego).
- Falta en el firmware: un campo del portal para el certificado de la CA, guardarlo en la
  NVS y pasarlo a `setCACert()`.

## Proveedor elegido (2026-11-21)
Al crear la cuenta, HiveMQ Cloud ya no tenía plan gratis: su opción más barata, Starter, cuesta
unos 249 USD al mes después de 15 días de prueba. Se eligió **EMQX Cloud Serverless**, que cumple
todos los requisitos de la decisión:

- Despliegue `avonitor` en Norteamérica (AWS), EMQX v5, **solo TLS (8883)**. El certificado es de
  DigiCert y se verifica con las CA del sistema; la raíz es *DigiCert Global Root G2*.
- **Límite de gasto en 0 USD («Free quota only»):** si se acaba la cuota gratis del mes (1 millón
  de minutos de sesión, 1 GB de tráfico), el broker se suspende en lugar de cobrar. Con los dos
  ingestores conectados todo el mes alcanza para unos 20 nodos.
- **Lista blanca de permisos:** el usuario `avonitor-ingestor` publica y se suscribe en
  `avonitor/v1/#`. Cada nodo usa como usuario su `node_id` y solo publica en
  `avonitor/v1/+/{node_id}/telemetry`, `…/status` y `…/cmd/irrigation/ack`, y solo se suscribe a
  `…/cmd/irrigation`. La regla para todos los usuarios niega `#`.
- Las contraseñas las crea la coordinación en la consola de EMQX y nunca pasan por el repositorio.
  El procedimiento de alta en los servidores del CIAI se gestiona por separado. El [entorno local](../../../infra/README.md) incluye un broker de desarrollo.
