# Requisitos y casos de uso de AvoNitor

Autores: Brayan Esteban Cruz Arango y Cesar Johan Casado Calderon. Unidades Tecnológicas de
Santander (UTS), Tecnología en Desarrollo de Sistemas Informáticos. Bucaramanga, 2026.

Este documento reemplaza al [informe en PDF](use_cases/informe-requerimientos-casos-de-uso.pdf),
que queda como versión anterior. Los identificadores (RF, RNF, CU) de aquí son los que se
citan en el código, las PR y las pruebas.

## Contexto y alcance

El aguacate es sensible a los cambios de temperatura y de disponibilidad de agua, y
adaptar su manejo al clima es una de las necesidades del cultivo (FAO, 2023). Los sistemas
de riego con sensores IoT y aprendizaje automático muestran que se puede decidir cuándo
regar con datos del suelo y del clima (Del-Coco et al., 2024; Díaz et al., 2025).

AvoNitor mide el suelo y el ambiente con nodos ESP32, consulta el pronóstico de lluvia,
guarda los datos, los muestra en una aplicación web, clasifica con un modelo supervisado si
conviene regar, genera alertas y controla la bomba de riego con cortes de seguridad. La
arquitectura está en [`arquitectura/vision-general.md`](arquitectura/vision-general.md) y el
stack en el [ADR 0002](arquitectura/decisiones/0002-stack-tecnologico.md).

En este documento, «predicción» significa solo clasificar la necesidad de riego: «riego
recomendado» o «riego no recomendado».

## 1. Actores

| Actor | Tipo | En el sistema |
|---|---|---|
| Administrador agrícola | Persona | Usuario con `role = farmer`. Supervisa el cultivo, riega a mano, registra pH y genera reportes |
| Administrador del sistema | Persona | Usuario con `role = admin`. Hace todo lo del administrador agrícola y además gestiona usuarios, nodos y el servicio climático |
| Técnico de mantenimiento | Persona | Usuario con `role = technician` [PROVISIONAL]. Ve todas las fincas; da de alta y revisa nodos (código de conexión, prueba en vivo, kit y salud de sensores), marca el levantamiento de la finca y revisa el servicio climático. No gestiona usuarios, fincas, lotes, bombas, reglas de alerta ni los ajustes de riego reservados al administrador |
| Nodo sensor ESP32 | Externo (hardware) | `firmware/sensor-node`. Envía lecturas y estado, y ejecuta las órdenes del relé |
| Servicio climático Open-Meteo | Externo (servicio) | `integrations/weather.py`. Entrega precipitación y probabilidad de lluvia |

La base de datos (PostgreSQL) y el módulo de aprendizaje automático (`services/inference`)
son parte de AvoNitor, no actores: aparecen dentro del límite del sistema en el diagrama.

El actor «técnico de mantenimiento» se agregó [PROVISIONAL] a pedido de las personas que
probaron la plataforma («rol de mantenimiento de hardware y software»): sus permisos los eligió
el responsable del desarrollo y quedan pendientes de confirmar por la coordinación
(`modelo-datos.md` §12).

## 2. Requisitos funcionales

Prioridad MoSCoW: **Debe**, **Debería**, **Podría**. Cada criterio dice cómo se comprueba.

| ID | Requisito | Criterio verificable | Prioridad |
|---|---|---|---|
| RF-01 | Autenticar usuarios | Con correo y contraseña válidos se obtiene una sesión según el rol; con credenciales inválidas, `401` y ninguna función queda disponible | Debe |
| RF-02 | Cerrar sesión | Al salir, la web descarta el token y vuelve a `/login`; las pantallas privadas ya no cargan | Debe |
| RF-03 | Administrar usuarios | El administrador del sistema crea y elimina usuarios; un `farmer` recibe `403`. No se puede eliminar la cuenta propia ni al único administrador | Debería |
| RF-04 | Capturar variables del cultivo | El nodo mide humedad del suelo (%), temperatura (°C), humedad ambiental (%) y si hay luz o no (salida digital de la LDR, ver RF-08) | Debe |
| RF-05 | Transmitir telemetría | El nodo publica cada lectura por Wi-Fi en JSON con MQTT en `avonitor/v1/{farm}/{node}/telemetry`, válida contra `contracts/schemas/telemetry.v2.json` (DEC-002) | Debe |
| RF-06 | Obtener información climática | El sistema consulta Open-Meteo para cada finca y guarda precipitación (mm) y probabilidad de lluvia (%) con la hora de consulta | Debe |
| RF-07 | Almacenar información | Lecturas, clima, resultados del modelo, órdenes de riego y estados quedan en PostgreSQL y se pueden consultar después | Debe |
| RF-08 | Consultar el estado actual | La web muestra por nodo humedad del suelo (%), temperatura (°C), humedad ambiental (%), luminosidad como «hay luz / no hay luz» (salida digital de la LDR, sin lux ni nivel), estado de la bomba (encendida o apagada) y la última clasificación del modelo. Una lectura con más de 5 min se marca como desactualizada | Debe |
| RF-09 | Gráficos y estadísticas | La web grafica cada variable en 24 h, 7 días y 30 días, con promedio, mínimo y máximo | Debería |
| RF-10 | Reportes | Se generan reportes diarios, semanales o mensuales con resumen agroclimático, agua aplicada y alertas, descargables en PDF y CSV | Podría |
| RF-11 | Gestión predictiva del riego | Con cada lectura nueva y el clima vigente, el modelo clasifica «riego recomendado» o «no recomendado»; la web muestra la recomendación con su motivo y se guarda con fecha y versión del modelo | Debe |
| RF-12 | Alertas por umbrales | Cuando una variable cruza un umbral de [`agronomia/umbrales.md`](agronomia/umbrales.md) o una regla de la sección 4, se crea una alerta visible en la web | Debe |
| RF-13 | Controlar el riego | El sistema envía al nodo órdenes de encender o apagar la bomba por el relé y registra la confirmación (ack) del nodo | Debe |
| RF-14 | Registrar el consumo de agua | Por cada riego se guarda el volumen en litros, estimado como tiempo de bomba encendida × caudal nominal de la bomba (L/min, configurable por nodo). Si se instala un caudalímetro (opcional), se guarda el volumen medido y se compara con la estimación. Sin caudal nominal configurado, el riego queda sin volumen, nunca con un valor inventado | Debería |
| RF-15 | Riego manual y modo automático | El administrador agrícola activa o desactiva el modo automático y puede regar a mano eligiendo una duración de 1 a 60 min (60 a 3600 s, DEC-003); fuera de ese rango, la orden se rechaza | Debe |
| RF-16 | Corte de seguridad | El riego se interrumpe o no arranca si dura más de 60 min, si las lecturas son inconsistentes o faltan (RF-21), o, en modo automático, si la probabilidad de lluvia es ≥ 70 %. En el riego manual la lluvia prevista no bloquea: solo muestra un aviso (DEC-004); el tiempo máximo y las lecturas inválidas sí lo cortan. Cada corte queda registrado con su motivo | Debe |
| RF-17 | Historial de riegos | Cada riego guarda fecha, hora de inicio y fin, duración, volumen (L, RF-14), origen (automático o manual) y motivo de fin | Debe |
| RF-18 | Gestión de finca y nodos | El administrador del sistema registra nodos y los asocia a un lote; la web muestra si cada nodo está en línea o desconectado | Debería |
| RF-19 | Registro manual de pH | Un formulario guarda el pH tomado en campo (0 a 14, un decimal), con nodo o lote, fecha no futura y notas opcionales | Podría |
| RF-20 | Configurar umbrales sin código | Desde la web, el administrador del sistema cambia por nodo la humedad mínima de disparo, la duración máxima del riego (nunca más de 60 min), el intervalo de lectura y el caudal nominal de la bomba; un valor fuera de rango se rechaza con un mensaje que dice el rango, y el cambio aplica sin redesplegar. Son parámetros, no secretos: las claves y credenciales nunca se editan desde la web | Debería |
| RF-21 | Validar lecturas y supervisar nodos | Se descarta toda lectura fuera del rango físico del contrato y se registra por qué; si un nodo no envía datos en más de 10 min, se genera una alerta | Debe |
| RF-22 | Exportar datasets | Se descarga en CSV, por periodo y nodo, la telemetría, el clima y los riegos, con las columnas de `ml/configs/irrigation.yaml` | Debería |

Notas:

- **RF-08 y RF-04:** la luz la mide un módulo LDR por su salida digital `DO` (GPIO16), con
  el umbral que fija su potenciómetro: dice si hay luz o no, no cuánta. El contrato
  `telemetry.v2` la publica como `light_detected` y `irrigation.yaml` la usa como 0/1
  (ver el [README de hardware](hardware/README.md)).
- **RF-13 y RF-08:** la bomba la enciende el relé. El campo `valve_open` de
  `node-status.v1` significa «bomba o válvula encendida» (relé activado), aunque el
  prototipo riega con una bomba y no con una electroválvula.
- **RF-14:** el prototipo no tiene caudalímetro en la lista de materiales, por eso el
  volumen se estima. El caudal nominal se mide una vez (llenando un recipiente
  conocido) y se guarda en la configuración del nodo (`nominal_flow_lpm` en el
  [modelo de datos](arquitectura/modelo-datos.md)). **[POR CONFIRMAR]** si se agrega
  el caudalímetro; el modelo de datos ya distingue litros medidos, estimados y simulados.
- **RF-15:** el mínimo de 1 min es el que valida la web **[HECHO]**: el selector de
  duración no baja de 1 min ni pasa de `max_duration_s` (DEC-003). La API y el core
  rechazan una orden manual de menos de 60 s o de más de 3600 s (`422`). El contrato
  `irrigation-command.v1` sigue aceptando `duration_s` desde 1 s: el nodo es la última
  barrera y solo comprueba lo que dice el contrato.
- **RF-16:** la regla de lluvia está **decidida** (DEC-004): solo cuenta la probabilidad
  de lluvia (`precipitation_probability_pct` ≥ 70 %), sin umbral de milímetros previstos,
  y solo bloquea el riego automático; el manual muestra un aviso. El motivo de cada corte
  se guarda en el riego (`end_reason`) y genera una alerta. La regla la aplica el core en
  la recomendación (`domains/irrigation/recommendation.py`, `RAIN_BLOCK_PROBABILITY_PCT`).

## 3. Requisitos no funcionales

| ID | Requisito | Criterio |
|---|---|---|
| RNF-01 | Exactitud del modelo | Exactitud ≥ 80 % en el conjunto de prueba |
| RNF-02 | Calidad de clasificación | F1 ≥ 0,80 para la clase «riego recomendado» |
| RNF-03 | Confiabilidad de transmisión | Pérdida ≤ 5 % sobre 1440 lecturas por nodo al día (huecos en `seq`) |
| RNF-04 | Latencia de alertas | ≤ 10 s entre la lectura que dispara la alerta y su aparición en la web, en red normal |
| RNF-05 | Confiabilidad del control de riego | ≥ 95 % de las órdenes enviadas se ejecutan y confirman con ack |
| RNF-06 | Seguridad de comunicación | TLS 1.3 en HTTPS y MQTTS; tokens JWT con expiración ≤ 24 h |
| RNF-07 | Interoperabilidad | El 100 % de los mensajes JSON valida contra su esquema de `contracts/` |
| RNF-08 | Persistencia | Los datos se conservan al menos 24 meses |
| RNF-09 | Usabilidad | Puntaje SUS ≥ 75, y el 80 % de los usuarios completa una tarea típica en ≤ 3 min |
| RNF-10 | Modularidad | El módulo de aprendizaje automático se reemplaza como servicio aparte sin cambiar el firmware ni la base de datos |
| RNF-11 | Frecuencia de muestreo | 1 lectura por minuto por nodo (± 2 s) |
| RNF-12 | Operación continua | ≥ 72 h seguidas sin intervención manual |
| RNF-13 | Tolerancia a desconexiones | El nodo guarda hasta 120 lecturas (~2 h) sin conexión y las reenvía al reconectarse |
| RNF-14 | Seguridad eléctrica | El relé arranca apagado en cada reinicio. El firmware corta el relé a los 60 min con un temporizador por software del ESP32, aunque no llegue la orden de apagado ni haya conexión, y el backend rechaza órdenes de más de 60 min. El diseño no tiene temporizador por hardware |
| RNF-15 | Rendimiento web | El histórico de 30 días de un nodo carga en < 1 s |
| RNF-16 | Diseño adaptable | Sin desplazamiento horizontal desde 390 px de ancho |
| RNF-17 | Datos personales | Tratamiento según la Ley 1581 de 2012 y la política publicada en la web |
| RNF-18 | Consumo del nodo | Potencia promedio ≤ 1,5 W en una ventana de 60 min, sin contar la bomba. Los picos de transmisión Wi-Fi son mayores (~1,6 W) |
| RNF-19 | Disponibilidad | Backend y web disponibles ≥ 99 % durante la ventana de prueba de 72 h (RNF-12), con una caída continua máxima de 15 min |

- **RNF-18:** se mantiene 1,5 W como promedio y no como pico porque lo que dimensiona la
  fuente es la energía en el tiempo; el pico de Wi-Fi dura poco en cada envío por minuto.
  La bobina del relé solo consume mientras riega (relé activado), así que el cálculo de
  la rama de control del [hardware](hardware/README.md), que la incluye, es el peor caso y
  no el consumo en reposo. **[POR CONFIRMAR]** con una medición del nodo armado.
- **RNF-19:** se mide con un chequeo de salud cada minuto durante la prueba de 72 h; el
  porcentaje es minutos con respuesta correcta sobre minutos totales.
- RNF-01 a RNF-05, RNF-12, RNF-18 y RNF-19 se miden con el prototipo y datos reales. Las
  pruebas automáticas comprueban que el sistema registra lo necesario para medirlos.

## 4. Umbrales y reglas operativas

Los umbrales agronómicos (humedad del suelo, temperatura, humedad relativa, luminosidad,
lluvia acumulada) tienen una sola fuente: [`agronomia/umbrales.md`](agronomia/umbrales.md).
Aquí solo están las reglas del sistema, que no dependen del cultivo:

| Regla | Valor | Qué hace | RF / RNF |
|---|---|---|---|
| Duración máxima del riego | 60 min continuos | Corte de emergencia en el nodo y en el backend | RF-16, RNF-14 |
| Duración del riego manual | 1 a 60 min (60 a 3600 s) | Fuera del rango, la orden se rechaza | RF-15 |
| Antigüedad de la lectura | > 5 min | La lectura se muestra como desactualizada | RF-08 |
| Nodo sin datos | > 10 min | Alerta de nodo desconectado; el riego automático de ese nodo no arranca | RF-16, RF-21 |
| Lectura fuera del rango físico | Rangos de `telemetry.v2` | Se descarta y se registra | RF-21 |
| Pronóstico de lluvia | Probabilidad ≥ 70 % (`precipitation_probability_pct`), sin umbral de mm previstos | Inhibe el riego automático; en el manual solo muestra un aviso (DEC-004) | RF-16 |

## 5. Diagrama de casos de uso

Todos los casos del administrador agrícola y del administrador del sistema, salvo
«Iniciar sesión», incluyen «Iniciar sesión» («include»). Para no llenar el diagrama de
flechas, esa relación se indica con la nota dentro del sistema.

```mermaid
flowchart LR
    AGR["Administrador agrícola<br>(farmer)"]
    ADS["Administrador del sistema<br>(admin)"]
    ESP["Nodo sensor ESP32"]
    OM["Servicio climático<br>Open-Meteo"]

    subgraph AvoNitor
        direction TB
        NOTA["Nota: todos los casos del administrador agrícola<br>y del administrador del sistema «include» CU-01"]
        CU01(["CU-01 Iniciar sesión"])
        CU11(["CU-11 Cerrar sesión"])
        CU02(["CU-02 Consultar estado del cultivo"])
        CU03(["CU-03 Ver gráficos y estadísticas"])
        CU10(["CU-10 Generar reportes"])
        CU18(["CU-18 Exportar datasets"])
        CU13(["CU-13 Regar a mano y cambiar el modo"])
        CU15(["CU-15 Configurar umbrales"])
        CU16(["CU-16 Registrar pH"])
        CU17(["CU-17 Gestionar nodos"])
        CU09(["CU-09 Gestionar usuarios"])
        CU04(["CU-04 Capturar y transmitir lecturas"])
        CU05(["CU-05 Obtener clima"])
        CU06(["CU-06 Clasificar necesidad de riego"])
        CU07(["CU-07 Generar alertas"])
        CU08(["CU-08 Activar y desactivar riego"])
        CU12(["CU-12 Registrar consumo de agua"])
        CU14(["CU-14 Cortar el riego por seguridad"])
        ML[("Módulo de aprendizaje automático")]
        BD[("Base de datos PostgreSQL")]
    end

    ADS -->|generalización| AGR

    AGR --- CU01
    AGR --- CU11
    AGR --- CU02
    AGR --- CU03
    AGR --- CU07
    AGR --- CU10
    AGR --- CU18
    AGR --- CU13
    AGR --- CU16
    AGR --- CU17
    ADS --- CU09
    ADS --- CU15
    ADS --- CU17

    ESP --- CU04
    ESP --- CU08
    ESP --- CU12
    ESP --- CU14
    CU05 --- OM

    CU08 -.->|«include»| CU06
    CU08 -.->|«include»| CU12
    CU13 -.->|«include»| CU12
    CU07 -.->|«extend»| CU04
    CU14 -.->|«extend»| CU08
    CU14 -.->|«extend»| CU13

    CU06 --- ML
    CU04 --- BD
    CU05 --- BD
    CU06 --- BD
```

El administrador del sistema hereda los casos del administrador agrícola (flecha de
generalización). La base de datos y el módulo de aprendizaje automático están dentro del
límite del sistema porque son componentes de AvoNitor.

## 6. Casos de uso

| CU | Actor | Disparador | Flujo | Resultado | RF |
|---|---|---|---|---|---|
| CU-01 Iniciar sesión | Administrador agrícola, administrador del sistema | Abre la web sin sesión | Escribe correo y contraseña; la API los valida y entrega un JWT con su rol | Sesión con la navegación de su rol, o rechazo | RF-01 |
| CU-02 Consultar estado del cultivo | Administrador agrícola | Entra al panel | Ve las últimas lecturas por nodo, el clima, el estado de la bomba y la última clasificación | Vista actual; lo de más de 5 min, marcado | RF-08, RF-07 |
| CU-03 Ver gráficos y estadísticas | Administrador agrícola | Pide tendencias de una variable | Elige nodo, variable y periodo (24 h, 7 d, 30 d) | Gráfica con promedio, mínimo y máximo en < 1 s | RF-09 |
| CU-04 Capturar y transmitir lecturas | Nodo sensor ESP32 | Cada 60 s | Lee los sensores, arma el JSON y lo publica; el sistema lo valida y lo guarda | Lectura guardada o descartada con su motivo | RF-04, RF-05, RF-07, RF-21 |
| CU-05 Obtener clima | Servicio climático Open-Meteo | Cada hora, por finca | El sistema consulta el pronóstico y guarda precipitación y probabilidad de lluvia | Pronóstico vigente disponible | RF-06, RF-07 |
| CU-06 Clasificar necesidad de riego | Nodo sensor ESP32 (su lectura dispara el caso) | Lectura nueva con clima vigente | El sistema envía las variables al módulo de aprendizaje automático y guarda el resultado con la versión del modelo | «Riego recomendado» o «no recomendado», con motivo | RF-11, RF-07 |
| CU-07 Generar alertas | Administrador agrícola (la recibe) | Lectura fuera de umbral o nodo sin datos > 10 min | El sistema compara con los umbrales y las reglas operativas y crea la alerta | Alerta visible en ≤ 10 s | RF-12, RF-21 |
| CU-08 Activar y desactivar riego | Nodo sensor ESP32 | Riego recomendado en modo automático | El sistema revisa los bloqueos (CU-14), envía la orden con su duración y espera el ack | Bomba encendida y apagada; riego en el historial | RF-13, RF-15, RF-17 |
| CU-09 Gestionar usuarios | Administrador del sistema | Necesita dar o quitar acceso | Crea un usuario (nombre, correo, rol) o elimina uno, con confirmación | Usuario creado o eliminado | RF-03 |
| CU-10 Generar reportes | Administrador agrícola | Pide un informe de un periodo | Elige periodo y nodos; el sistema resume variables, riegos, litros y alertas | Reporte en PDF o CSV | RF-10, RF-17 |
| CU-11 Cerrar sesión | Administrador agrícola, administrador del sistema | Pulsa «Salir» | La web descarta el token y vuelve a `/login` | Sesión cerrada | RF-02 |
| CU-12 Registrar consumo de agua | Nodo sensor ESP32 | Fin de un riego | El sistema calcula el volumen con el tiempo encendido y el caudal nominal (o con el caudalímetro, si existe) | Litros guardados en el riego | RF-14, RF-17 |
| CU-13 Regar a mano y cambiar el modo | Administrador agrícola | Quiere regar ya o pausar el automático | Elige la duración (1 a 60 min) o el modo; el sistema revisa los bloqueos (si hay lluvia prevista, solo avisa) y envía la orden | Riego en curso con cuenta regresiva, o modo cambiado | RF-15, RF-13, RF-17 |
| CU-14 Cortar el riego por seguridad | Nodo sensor ESP32 | Más de 60 min, lecturas inconsistentes o lluvia ≥ 70 % (automático) | El nodo o el backend apagan el relé, marcan el riego y generan una alerta | Bomba apagada y motivo registrado | RF-16 |
| CU-15 Configurar umbrales | Administrador del sistema | Cambio de temporada o calibración | Cambia por nodo la humedad de disparo, la duración máxima, el intervalo de lectura o el caudal nominal; el sistema valida los límites | Configuración aplicada sin redesplegar | RF-20 |
| CU-16 Registrar pH | Administrador agrícola | Midió el pH en campo | Elige nodo o lote, escribe el pH, la fecha y notas | Medición guardada en el historial | RF-19 |
| CU-17 Gestionar nodos | Administrador del sistema (registra); administrador agrícola (consulta) | Llega un nodo nuevo o se revisa la finca | Registra el nodo y lo asocia a un lote; ve si cada nodo está en línea | Nodo registrado y su estado visible | RF-18 |
| CU-18 Exportar datasets | Administrador agrícola | Necesita datos para reentrenar el modelo | Elige periodo y nodos; el sistema arma el CSV | Archivo CSV descargado | RF-22 |

[`diseno/pantallas.md`](diseno/pantallas.md) deja el alta de nodos fuera de la primera
versión de la web; CU-17 la pide como requisito Debería.

## 7. Trazabilidad

Requisito → casos de uso que lo cubren. Todos los RF tienen al menos un caso de uso.

| RF | Casos de uso |
|---|---|
| RF-01 | CU-01 |
| RF-02 | CU-11 |
| RF-03 | CU-09 |
| RF-04 | CU-04 |
| RF-05 | CU-04 |
| RF-06 | CU-05 |
| RF-07 | CU-02, CU-04, CU-05, CU-06 |
| RF-08 | CU-02 |
| RF-09 | CU-03 |
| RF-10 | CU-10 |
| RF-11 | CU-06 |
| RF-12 | CU-07 |
| RF-13 | CU-08, CU-13 |
| RF-14 | CU-12 |
| RF-15 | CU-08, CU-13 |
| RF-16 | CU-14 |
| RF-17 | CU-08, CU-10, CU-12, CU-13 |
| RF-18 | CU-17 |
| RF-19 | CU-16 |
| RF-20 | CU-15 |
| RF-21 | CU-04, CU-07 |
| RF-22 | CU-18 |

Los RNF se verifican sobre los casos de uso que los afectan: RNF-04 en CU-07, RNF-05 en
CU-08 y CU-13, RNF-11 y RNF-13 en CU-04, RNF-14 en CU-14, RNF-15 en CU-03, RNF-06 en
CU-01 y RNF-17 en CU-09.

## 8. Fuera del alcance

- Predicción de cosecha o rendimiento.
- Diagnóstico de plagas y enfermedades (es la siguiente etapa del proyecto, con sus propios
  requisitos).
- Dosificación de agroquímicos o fertirriego.
- Gestión contable o comercial de la finca.

## 9. Decisiones

Los números empiezan en DEC-002: DEC-001 no existe en este documento y no se renumera,
porque las tarjetas del tablero ya citan DEC-002 a DEC-005.

### Decisiones tomadas

| ID | Decisión | Evidencia |
|---|---|---|
| DEC-002 | El nodo habla con el backend por **MQTT** (telemetría, estado y órdenes de riego). HTTP queda solo entre la web y la API | Lo decide el [ADR 0002](arquitectura/decisiones/0002-stack-tecnologico.md) y el [ADR 0003](arquitectura/decisiones/0003-separacion-de-servicios.md) separa el ingestor como capa MQTT. En el código: broker Mosquitto en `infra/compose.yaml` (servicio `mqtt`), ingestor con `aiomqtt` suscrito a `avonitor/v1/+/+/telemetry` y `…/status` (`services/ingestor/src/avonitor_ingestor/topics.py`, `main.py`), tópicos en [`contracts/mqtt-topics.md`](../contracts/mqtt-topics.md) y el broker que se escribe en el portal de configuración del nodo (`firmware/sensor-node/src/net/provisioning.cpp`). La API no tiene ningún endpoint de telemetría. En producción el broker es uno gestionado con TLS (DEC-005) |
| DEC-003 | El riego manual dura de **1 a 60 min** | Es lo que valida la web: `MIN_MINUTES = 1` y el tope `max_duration_s` en `apps/web/src/features/irrigation/components/DurationStepper.jsx`. El contrato `irrigation-command.v1` admite `duration_s` de 1 a 3600 s; la API y el core rechazan menos de 60 s (`MIN_MANUAL_DURATION_S` en `domains/irrigation/schemas.py`) |
| DEC-004 | La lluvia prevista **no** bloquea el riego manual, y en el automático solo cuenta la **probabilidad de lluvia ≥ 70 %** (`precipitation_probability_pct`), sin umbral de milímetros previstos | Aprobada por la coordinación. En el manual la persona decide y la web le muestra un aviso antes de confirmar; el corte por tiempo máximo y por lecturas inválidas sí aplica. La aplica el core en la recomendación (`domains/irrigation/recommendation.py`) |
| DEC-005 | En el despliegue, nodos e ingestores se conectan a un **broker MQTT gestionado** con **TLS en el 8883**, con una credencial por nodo y permisos por tópico. Ningún servidor del CIAI abre un puerto MQTT | [ADR 0011](arquitectura/decisiones/0011-broker-mqtt-gestionado.md). El firmware ya habla MQTT sobre TLS en el 8883 (`firmware/sensor-node/src/net/mqtt_link.cpp`); falta cargar el certificado de la CA desde el portal. El Mosquitto de `infra/` queda solo para desarrollo |

### Decisiones abiertas

Ninguna por ahora.

## Referencias

Del-Coco, M., Leo, M., & Carcagnì, P. (2024). Machine learning for smart irrigation in
agriculture: How far along are we? *Information, 15*(6), 306.
https://doi.org/10.3390/info15060306

Díaz, J., Quiñonez, Y., De-la-Hoz-Franco, E., Butt-Aziz, S., Mercado, T., & Salcedo, D.
(2025). Information and communication technologies used in precision agriculture: A
systematic review. *AgriEngineering, 7*(6), 167. https://doi.org/10.3390/agriengineering7060167

FAO. (2023). *Ripe for change: Adapting avocado production to a changing climate*. Food and
Agriculture Organization of the United Nations. https://doi.org/10.4060/cc7119en

Giraldo Pinedo, E. O. (2022). *Desarrollo de un sistema agrícola de bajo costo para la
optimización de recursos hídricos basado en Internet de las Cosas (IoT)*.
Universidad Autónoma de Bucaramanga.
