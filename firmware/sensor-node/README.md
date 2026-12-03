# Nodo sensor (ESP32, C++ sobre Arduino con PlatformIO)

Mide la humedad del suelo (YL-100), la temperatura y la humedad del aire (DHT22) y si hay luz
o no (salida digital de la LDR). Se conecta al broker MQTT con el estado y el Last Will, publica
una lectura `telemetry.v2` por minuto (con hora UTC por NTP; sin conexión guarda hasta 120 y las
reenvía al volver; un reintento lleva la misma hora que el primer intento, para que el servidor
lo reconozca como reenvío) y recibe las órdenes de riego; ejecutarlas con el relé todavía falta («Qué
completa cada tarjeta del Hub», al final). Mensajes según [`contracts/`](../../contracts/README.md); pines y circuito en
[`docs/hardware/`](../../docs/hardware/README.md); por qué C++ en el
[ADR 0007](../../docs/arquitectura/decisiones/0007-firmware-en-cpp.md).

Este README tiene dos partes: **configurar un nodo desde el celular** (para cualquier persona) y
**para desarrollo** (compilar, cargar y probar el firmware).

---

## Configurar un nodo desde el celular

No hace falta computador. Necesitas el nodo, su fuente de 5 V, un celular y:

- el nombre y la contraseña de la red Wi-Fi de la finca (de **2,4 GHz**: el ESP32 no ve las de
  5 GHz) con salida a internet;
- el **código de conexión** del nodo. Lo da AvoNitor en **Sistema › Fincas y nodos › Conectar**
  ([ADR 0014](../../docs/arquitectura/decisiones/0014-codigo-de-conexion-del-nodo.md)): trae el
  servidor, el usuario, la contraseña, el certificado y los ids. Cópialo en el celular **antes**
  de conectarte a la red del nodo, que no tiene internet.

### El LED azul de la placa

| El LED… | Quiere decir |
|---|---|
| Parpadea despacio (1 vez por segundo) | El portal de configuración está abierto: puedes conectarte desde el celular |
| Parpadea rápido | Está buscando el Wi-Fi o el servidor |
| Está encendido fijo | Conectado y funcionando |
| Parpadea muy rápido mientras sostienes BOOT | Si sueltas ahora, se borra la configuración |

### Primera vez

1. **Enchufa el nodo.** Si nunca se ha configurado, a los pocos segundos el LED parpadea despacio.
2. **Conecta el celular a la red Wi-Fi `AvoNitor-XXXX`** (las XXXX cambian en cada nodo). Es una
   red sin contraseña. Si el celular avisa que «no tiene internet», elige seguir conectado.
3. **Se abre sola una página de AvoNitor.** Si no se abre, entra desde el navegador a
   `http://192.168.4.1`.
4. Toca **Configurar Wi-Fi**, elige la red de la finca en la lista y escribe su contraseña en
   **Contraseña del Wi-Fi** (marca **Mostrar contraseña** para revisarla). Si la red no aparece,
   toca **Buscar redes otra vez**.
5. En **Código de conexión**, mantén el dedo y toca **Pegar**. No llenes nada más: el código lo
   trae todo. Sin código, llena los campos de abajo (servidor, puerto, usuario, contraseña, ids y
   certificado); si escribes un id con mayúsculas o espacios, el nodo lo pasa a minúsculas con
   guiones («Nodo 01» queda `nodo-01`).
6. Toca **Guardar**. El nodo guarda todo, cierra la red `AvoNitor-XXXX` y se reinicia solo. Vuelve
   a la pantalla **Conectar** de AvoNitor: muestra en vivo si el nodo se conectó, si llegó su
   primera lectura, si responden los sensores y cómo está la señal, y qué revisar si algo falla.

Si quieres salir sin cambiar nada, toca **Salir**: el nodo sigue con lo que tenía. El portal
**se cierra solo a los 5 minutos**. Si no alcanzaste, vuelve a abrirlo con el botón (abajo).

### Si te equivocaste o cambió algo

- **Contraseña del Wi-Fi equivocada o cambió la red:** el LED se queda parpadeando rápido. El nodo
  no abre el portal por su cuenta (así nadie puede forzarlo apagando el Wi-Fi). Ábrelo con el botón
  y vuelve a elegir la red.
- **Datos del servidor equivocados:** igual, el LED parpadea rápido. Abre el portal y pega un
  código nuevo (o corrige solo el campo que estaba mal). Un código mal copiado no se guarda y el
  nodo sigue con lo que tenía.
- **LED fijo pero no llegan lecturas:** el nodo necesita la hora de internet (NTP, puerto UDP 123)
  para fechar cada lectura. Si la red la bloquea, las lecturas se guardan en el nodo (hasta 120,
  ~2 h) y salen cuando consiga la hora. En el monitor serie no aparece «[reloj]» o la cola crece.
- **Un campo vacío no borra nada:** en el portal, lo que dejes vacío se queda como estaba. Por eso
  el formulario nunca muestra la contraseña ni el servidor guardados. Para cambiar solo el Wi-Fi,
  deja vacíos los demás campos.
- **Un id con caracteres raros** (por ejemplo `/` o `+`) no se guarda y el nodo sigue con lo que
  tenía.

### Botón BOOT: abrir el portal o borrar la configuración

El botón **BOOT** está en la placa, al lado del conector USB. Úsalo **con el nodo ya encendido**:
si lo mantienes presionado mientras lo enchufas, el ESP32 entra en modo de carga de firmware y no
arranca (desenchúfalo y vuelve a enchufarlo sin tocar el botón).

| Mantén BOOT… | Suelta cuando el LED… | Qué pasa |
|---|---|---|
| 5 segundos | parpadea despacio | Se reinicia y abre el portal `AvoNitor-XXXX` por 5 minutos. Si no cambias nada, sigue con lo que tenía |
| 10 segundos | parpadea muy rápido | **Borra toda la configuración** (Wi-Fi, servidor e ids) y abre el portal como si fuera nuevo. Úsalo para entregar el nodo a otra finca |

Si había un riego en curso, cualquiera de los dos gestos apaga la bomba antes.

### Por qué la red `AvoNitor-XXXX` no tiene contraseña

Una contraseña fija en el firmware sería la misma para todos los nodos y estaría publicada en este
repositorio. Una contraseña al azar por nodo es más segura, pero el nodo no tiene pantalla: solo
se podría leer con un computador conectado por USB, y entonces el portal dejaría de servir a quien
está en el campo con un celular. Por eso la protección es otra:

- el portal **solo existe** en el primer arranque o cuando alguien sostiene el botón BOOT, es
  decir, con **acceso físico** al nodo;
- se **cierra a los 5 minutos** de abierto, aunque haya alguien conectado;
- **no muestra nada guardado** del servidor (un campo vacío conserva el valor) y no ofrece cargar
  firmware, borrar ni ver información del equipo (esas páginas de WiFiManager están bloqueadas);
- mientras está abierto, la bomba está apagada.

El riesgo que queda: alguien a pocos metros, justo en esos 5 minutos, podría conectarse antes que
tú. Si el nodo no aparece en la web con los datos que pusiste, bórralo (BOOT 10 s) y configúralo de
nuevo.

---

## Para desarrollo

### Instalar

1. [VS Code](https://code.visualstudio.com/) con la extensión **PlatformIO IDE**
   (`platformio.platformio-ide`). La primera compilación descarga el compilador del ESP32
   (~10 min).
2. Para las pruebas en el PC: `gcc` y `g++` del sistema (Linux y macOS ya los traen o se instalan
   con el gestor de paquetes; en Windows, MSYS2 o WSL).

Sin VS Code, en una terminal, con PlatformIO en su propio entorno de Python:

```bash
python3 -m venv ~/.platformio-venv && ~/.platformio-venv/bin/pip install platformio
export PATH="$HOME/.platformio-venv/bin:$PATH"   # para usar «pio» en esta terminal
```

### Comandos (desde `firmware/sensor-node/`)

```bash
pio run -e esp32dev                 # compilar
pio run -e esp32dev -t upload       # cargar al ESP32 conectado por USB
pio device monitor -e esp32dev      # monitor serie (115200 baudios)
pio test -e native                  # pruebas de la lógica en el PC
pio run -e esp32dev -t erase        # borrar TODA la flash (también la configuración)
pio run -e collector -t upload      # cargar el modo recolección (abajo)
```

En VS Code son los botones de la barra de PlatformIO (✓ compilar, → cargar, enchufe = monitor).
Después de cargar, configura el nodo con el portal (arriba): **ningún dato de red va en el código**.

### Recolectar datos para el modelo (modo recolección)

El entorno `collector` sirve para juntar lecturas reales para entrenar el modelo de riego sin
Wi-Fi ni broker (por ejemplo, en el laboratorio). Usa **las mismas clases de sensores y la misma calibración** que
el firmware oficial (`src/sensors/`, `include/defaults.h`), pero no tiene Wi-Fi, MQTT, portal ni
relé: no hay que configurar nada. Cada 5 s (`COLLECTOR_READ_INTERVAL_MS` en `platformio.ini`; el
oficial mide cada 60 s) manda por el USB una línea CSV y
el PC la guarda con la hora UTC (sin red, el ESP32 no tiene reloj).

1. **Desconecta la bomba.** El modo recolección no configura GPIO26 (queda como entrada, igual que
   con el prototipo v1.5), pero el nivel del relé sigue [POR CONFIRMAR] y es mejor no arriesgar.
2. **Carga el firmware** desde `firmware/sensor-node/`:

   ```bash
   pio run -e collector -t upload --upload-port COM3
   ```

   Si sale `Wrong boot mode detected` o se queda en `Connecting...`, la placa no entra sola en
   modo de carga (pasa con varios DevKit con CH340): mantén presionado **BOOT** cuando aparezca
   `Connecting...` y suéltalo cuando empiece `Writing at ...`.
3. **Registra** desde la raíz del repositorio. Corre hasta Ctrl+C y guarda cada lectura apenas
   llega, así que desconectar el cable no pierde lo ya guardado:

   ```bash
   uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.serial_collector \
       record --port COM3 --node-id nodo-lab-01 --place "Maceta 1, laboratorio" \
       --latitude 7.06 --longitude -73.10 --variety hass
   ```

   El monitor serie (`pio device monitor`) y el registrador no pueden tener el puerto abierto a la
   vez. Las coordenadas son las del lugar donde está la sonda (las usa quien entrena para unir el
   clima de Open-Meteo); no pongas la dirección de una persona.
4. **Anota lo que pase**, desde otra consola, mientras `record` sigue corriendo. Sin estas notas
   una subida de humedad no se distingue de un riego:

   ```bash
   uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.serial_collector \
       note --node-id nodo-lab-01 "Riego a mano: 500 ml"
   ```

   Anota los riegos (con cantidad), la lluvia sobre la sonda, si se movió o se limpió la sonda y si
   se cambió el potenciómetro de la LDR.

Queda en `ml/data/raw/irrigation/node-readings/<node_id>/` (fuera de git):

| Archivo | Qué tiene |
|---|---|
| `readings-AAAA-MM-DD.csv` | Una fila por lectura, un archivo por día UTC: `received_at` (UTC), `node_id`, `session`, `seq`, `uptime_ms`, `soil_adc_raw`, `soil_moisture_pct`, `air_temperature_c`, `air_humidity_pct`, `light_detected` (1/0). Un sensor que falló o se salió de los rangos de `telemetry.v2` queda **vacío**, nunca en 0 |
| `events.csv` | Las notas de `note`, con su hora UTC |
| `manifest.json` | Lugar, coordenadas, variedad y cada sesión con su calibración (`soil_adc_dry`, `soil_adc_wet`, firmware) |

Una **sesión** nueva empieza cada vez que se corre `record`, cuando el nodo se reinicia (`seq`
vuelve a 0) o cuando cambia la calibración. Para entregar los datos, comprime la carpeta del nodo
y súbela a **Archivos** del proyecto en el CIAI Hub (`ml/data/README.md`); nunca a git.

El formato de la línea está en `src/collector/collector_format.h` (lo prueba
`test/test_collector_format/`) y lo lee `ml/src/avonitor_ml/tasks/irrigation/node_readings.py`:
si cambia uno, cambia el otro y sube `COLLECTOR_FORMAT_VERSION`.

### Configuración y secretos

- Wi-Fi, servidor, usuario, contraseña e ids se escriben en el portal y se guardan en la NVS del
  ESP32 (la red Wi-Fi en la del driver Wi-Fi; el resto en el espacio `avonitor` con `Preferences`).
  No existe `config.h` ni `secrets.h`; `.gitignore` los bloquea igual por si alguien los crea.
- La contraseña nunca se imprime: WiFiManager se compila con `WM_NODEBUG` (su depuración imprime
  los valores del formulario) y el firmware solo registra la finca, el nodo y si hay cifrado.
- **TLS:** con el puerto 8883 el nodo usa `WiFiClientSecure` y verifica el broker con el
  certificado de su CA, que se pega en el campo «Certificado del servidor» del portal (el PEM
  completo, con `-----BEGIN CERTIFICATE-----`). El campo es de una sola línea, así que
  `normalizeCaCert` (`src/net/node_config.cpp`) rearma el PEM y rechaza lo que no sea un
  certificado. Se guarda en la NVS (clave `mqtt_ca`) y un campo vacío conserva el guardado. Sin
  certificado no se conecta por TLS: no se usa `setInsecure()`, que dejaría que cualquiera se
  hiciera pasar por el broker y diera órdenes de riego. En producción el broker es gestionado
  ([ADR 0011](../../docs/arquitectura/decisiones/0011-broker-mqtt-gestionado.md)), y su CA la
  indica el proveedor. El certificado nunca va en el repositorio.
- Pendiente: la NVS no está cifrada (requiere activar el cifrado de la flash del ESP32); con el
  nodo en la mano y un computador se puede leer la contraseña del broker. Usa un usuario de MQTT
  por nodo, con permiso solo para sus tópicos.

### Estructura

```
platformio.ini            # env esp32dev (placa), collector (modo recolección) y native (pruebas); versiones exactas
include/pins.h            # GPIO de cada señal y nivel de activación del relé (RELAY_ACTIVE_LOW)
include/defaults.h        # intervalos, tope de riego, calibración del YL-100, portal (nada secreto)
include/portal_strings_es.h   # textos del portal (WiFiManager) en español
src/main.cpp              # orden de arranque y bucle sin bloqueos
src/actuators/relay.*     # relé: reposo seguro, duración obligatoria, corte por tiempo, emergencia
src/actuators/relay_guard.*   # reglas del relé sin hardware (se prueban en el PC)
src/sensors/soil.* air.* light.*   # lectura del hardware (YL-100, DHT22, LDR)
src/sensors/sensor_math.*      # ADC → %, promedio, luz digital (se prueban en el PC)
src/net/provisioning.*    # portal cautivo (WiFiManager) y NVS
src/net/node_config.*     # validación del formulario y de los ids (se prueba en el PC)
src/net/mqtt_link.*       # MQTT: reintentos, Last Will, suscripción a órdenes, TLS con la CA del portal
src/net/mqtt_topics.*     # tópicos y espera exponencial (se prueban en el PC)
src/net/button_gesture.*  # gestos del botón BOOT (se prueba en el PC)
src/net/telemetry_message.*  # arma el telemetry.v2 (sin valores fuera de su rango) y la hora ISO UTC (se prueba en el PC)
src/net/telemetry_buffer.*   # cola de 120 lecturas sin conexión, RNF-13 (se prueba en el PC)
src/net/utc_clock.*       # hora UTC por NTP para el `ts`
src/ui/status_led.*       # patrones del LED
src/collector/            # modo recolección (env collector): otro programa, no entra al oficial
test/                     # pruebas nativas (Unity)
prototipo/                # firmware v1.5 probado en el nodo real (evidencia, no se compila)
```

Los archivos que no tocan hardware (`*_guard`, `*_math`, `node_config`, `mqtt_topics`,
`button_gesture`, `collector_format`) no incluyen `Arduino.h`: así `pio test -e native` los compila en el PC. Lo que
se pueda probar sin la placa va en uno de esos archivos.

**Orden de arranque** (`setup()`): 1) relé en reposo antes que todo; 2) serie y LED;
3) configuración desde la NVS; 4) portal si no hay configuración o se pidió con BOOT; 5) sensores,
Wi-Fi y MQTT. El bucle no usa `delay()` largos: todo se decide con `millis()`.

**Salvaguardas del riego** (no negociables, `AGENTS.md`): el relé solo enciende con una duración de
1 s a `IRRIGATION_MAX_DURATION_S` (3600 s) y rechaza un segundo encendido mientras riega (encadenar
órdenes pasaría el tope); se apaga al cumplir la duración con dos cortes independientes (el bucle y
un `esp_timer` que sigue aunque el bucle se trabe); se apaga si se pierde la conexión con el broker,
al abrir el portal y al borrar la configuración.

### Bibliotecas (versiones fijadas en `platformio.ini`)

| Biblioteca | Versión | Por qué |
|---|---|---|
| `platformio/espressif32` | 7.1.3 | Núcleo Arduino-ESP32 2.0.17, estable y el que usan WiFiManager y las demás sin parches |
| `tzapu/WiFiManager` | 2.0.17 | El portal cautivo más usado en ESP32: modo no bloqueante, campos propios, menú configurable |
| `256dpi/MQTT` | 2.5.3 | Publica con QoS 1 (el contrato lo pide para telemetría y estado) y tiene Last Will retenido; PubSubClient solo publica con QoS 0 y no se actualiza desde 2020 |
| `bblanchon/ArduinoJson` | 7.4.3 | JSON sin `String` ni memoria dinámica descontrolada, para leer las órdenes de riego (la usa la tarjeta de comunicación). `telemetry.v2` se arma con `snprintf` para fijar un decimal y probarlo en el PC sin la biblioteca |
| `adafruit/DHT sensor library` | 1.4.7 | La misma del prototipo v1.5, ya probada con el DHT22 |
| `adafruit/Adafruit Unified Sensor` | 1.1.15 | Dependencia obligatoria de la anterior |

Tamaño actual del firmware (`pio run -e esp32dev`): flash 991 033 B de 1 310 720 B (75,6 %), RAM
estática 54 472 B de 327 680 B (16,6 %; ~4 KB son la cola de 120 lecturas). Casi todo es la pila Wi-Fi, el servidor del portal y TLS.
Si más adelante se agrega actualización por Wi-Fi (OTA), hará falta otra tabla de particiones.

### Qué completa cada tarjeta del Hub

Busca `TODO(hub:` en `src/`.

| Tarjeta | Qué falta |
|---|---|
| **Leer los sensores y controlar el relé en el ESP32** | Confirmar el nivel del relé (`RELAY_ACTIVE_LOW`) con el procedimiento de `docs/hardware/` y probar el arranque con un LED sin bomba; confirmar la lectura del YL-100 con el Wi-Fi encendido y la pausa entre muestras; validar los rangos de `telemetry.v2` y descartar lecturas inválidas (RF-21) |
| **Enviar la telemetría y recibir órdenes de riego** | Probar en la placa el reenvío de la cola cortando el Wi-Fi (RNF-13); validar `irrigation-command.v1`, llamar a `relay.start()`/`relay.stop()` y publicar el ack (`accepted`, `rejected` con el motivo, `completed`); completar `node-status.v1` (`uptime_s`, `valve_open`, `ts`) |
