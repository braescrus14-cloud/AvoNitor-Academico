# 0014 · Código de conexión del nodo y prueba en vivo

**Estado:** aceptada · 2026-11-24 (la coordinación eligió esta opción) · amplía el
[ADR 0011](0011-broker-mqtt-gestionado.md) en cómo llegan las credenciales al nodo; no cambia
`contracts/`

## Contexto

Conectar un nodo en producción pedía, desde el celular y en el portal del nodo, escribir a mano
el servidor de EMQX, el puerto 8883, el usuario, la contraseña, el certificado de la CA (un PEM
de ~1,3 KB) y los ids de la finca y del nodo. Antes, alguien tenía que crear el usuario y
**cuatro reglas de permisos por nodo** en la consola de EMQX. Si algo quedaba mal, la única señal
era el LED parpadeando rápido; para saber si llegaban lecturas había que mirar el monitor serie
o la base. Probar una placa en local exigía además levantar un broker abierto a toda la red.

Se pidió que conectar un nodo y probar su conexión por Wi-Fi fuera intuitivo y fácil.

| Opción | A favor | En contra |
|---|---|---|
| **Código de conexión + prueba en vivo; la contraseña se crea en AvoNitor y se pega en EMQX** | Un solo texto en el portal. La web guía paso a paso y dice qué falla. Sin integraciones nuevas | Queda un paso manual en la consola de EMQX (usuario y contraseña, ~30 s) |
| Lo mismo, y que el servidor cree el usuario en EMQX por su API | Sin pasos manuales | La documentación de EMQX Cloud **Serverless** no publica una API para usuarios ni permisos (solo la consola): no se escribe código contra una API supuesta |
| Solo la prueba en vivo | Lo más pequeño | El portal sigue pidiendo siete campos y el certificado |

## Decisión

- **Código de conexión** por nodo: `AVN1.` + base64url sin relleno de `servidor`, `puerto`,
  `usuario`, `contraseña`, `id de la finca`, `id del nodo` y el PEM de la CA (vacío sin TLS),
  separados por saltos de línea. Lo arma el core (`domains/devices/connection.py`) y lo lee el
  firmware (`src/net/connection_code.cpp`); las pruebas nativas usan códigos que salen del core.
- **El portal** pone primero el campo «Código de conexión». Con un código, el nodo toma todo de
  él (manda sobre lo guardado), pasa por las mismas reglas que el formulario escrito y guarda
  todo o nada. El formulario campo por campo sigue debajo.
- **La contraseña** del nodo la genera el core al preparar el código (32 caracteres al azar) y
  **no se guarda en AvoNitor**: viaja en la respuesta (`Cache-Control: no-store`, solo `admin`)
  para escribirla una vez en EMQX y dentro del código para el portal. El usuario es el
  `node_id`, como en el ADR 0011.
- **Permisos en EMQX** con el marcador `${username}`, una sola vez para todos los nodos
  (*Authorization › All Users*). Cada nodo sigue limitado a sus tópicos, como pide el ADR 0011.
- **El certificado de la CA** es público y no va en el repositorio: el servidor lo toma de su
  almacén (`/etc/ssl/certs/DigiCert_Global_Root_G2.pem` en Ubuntu) y lo pone en `.env` con
  `poner-mqtt-servidor.sh`.
- **Prueba en vivo** (`GET /devices/{id}/connection-check`, cada 5 s en la web): conexión con el
  servidor, primera lectura (o por qué el ingestor la descartó), sensores y señal Wi-Fi, con
  qué revisar en cada caso. Cuenta lo que llegó después de preparar el código.
- **En local**, `infra/local/start.sh --placa` abre el broker de desarrollo a la red y arma el
  código con la IP del PC. Sin `--placa`, el broker escucha solo en `127.0.0.1`, porque no pide
  usuario y cualquiera en la red podría mandarle órdenes de riego a una placa.

## Consecuencias

- Pantalla nueva **Sistema › Conectar nodo** y acceso desde cada nodo en Fincas y nodos.
- El servidor necesita `NODE_MQTT_HOST`, `NODE_MQTT_PORT` y `NODE_MQTT_CA_CERT`; sin ellos, la
  API responde 503 y dice qué falta.
- Preparar un código no desconecta a un nodo que ya funciona: su contraseña cambia cuando se
  edita en EMQX, y entonces hay que pegarle el código nuevo.
- Quien ve la pantalla tiene la contraseña del nodo, igual que antes quien la escribía en el
  portal. La respuesta no se guarda en caché, el código no se guarda en el navegador y la
  contraseña se ve solo con «Ver».
- Si EMQX publica una API de usuarios para Serverless, el paso manual se puede automatizar sin
  cambiar el código ni el firmware.
