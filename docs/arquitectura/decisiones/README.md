# Registro de decisiones de arquitectura (ADR)

Cada decisión importante queda escrita: contexto, decisión y consecuencias. Una decisión
no se borra; si cambia, se crea un ADR nuevo que la reemplaza.

| N.º | Decisión | Estado |
|---|---|---|
| [0001](0001-monorepo.md) | Un solo repositorio (monorepo) | Aceptada |
| [0002](0002-stack-tecnologico.md) | Stack: Python, JavaScript, MicroPython, MQTT, PostgreSQL | Aceptada (firmware reemplazado por 0007; Neon, por 0009) |
| [0003](0003-separacion-de-servicios.md) | Separar web, API, núcleo, ingestor e inferencia | Aceptada |
| [0004](0004-bibliotecas-interfaz-web.md) | Íconos, animaciones, avisos y fuentes de la web | Propuesta |
| [0005](0005-actualizacion-en-vivo-web.md) | La web se actualiza en vivo consultando la API cada 5 s | Propuesta |
| [0006](0006-consola-3d-web.md) | La web como consola con mapa 3D y línea de tiempo | Propuesta |
| [0007](0007-firmware-en-cpp.md) | Firmware del nodo en C++ (Arduino sobre ESP32) | Aceptada |
| [0008](0008-ingestor-pasarela-mqtt.md) | El ingestor es la única pasarela MQTT (la API no habla con el broker) | Aceptada |
| [0009](0009-base-de-datos-supabase.md) | Base de datos en Supabase (PostgreSQL gestionado), credenciales solo en `.env` | Aceptada |
| [0010](0010-modelo-riego-balance-hidrico.md) | Modelo de riego con etiqueta de balance hídrico y features de ventana | Propuesta |
| [0011](0011-broker-mqtt-gestionado.md) | Broker MQTT gestionado con TLS en el 8883; los servidores del CIAI no abren puertos | Aceptada |
| [0012](0012-levantamiento-y-geometria-de-la-finca.md) | Levantamiento en campo desde el celular y geometría real de la finca para el mapa | Propuesta |
| [0013](0013-ml-supervisor-de-los-datos.md) | El ML valida y prioriza los datos; las reglas fijas protegen | Propuesta |
| [0014](0014-codigo-de-conexion-del-nodo.md) | Código de conexión del nodo y prueba en vivo | Aceptada |
| [0015](0015-calibracion-de-la-sonda-en-el-servidor.md) | Calibración de la sonda del suelo en el servidor, con ajuste automático del punto mojado | Aceptada |

Plantilla: copia el último, cambia el número y llena *Contexto*, *Decisión* y *Consecuencias*.
