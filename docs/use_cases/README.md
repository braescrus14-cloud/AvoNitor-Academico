# Seguimiento de requisitos

Los requisitos, sus criterios y los casos de uso están en [`../requisitos.md`](../requisitos.md),
que es la única fuente. Aquí solo se sigue **dónde se implementa y en qué estado está** cada
uno; el texto de cada requisito no se copia para que no se desactualice. El
[informe en PDF](informe-requerimientos-casos-de-uso.pdf) es la versión anterior y su
numeración no coincide desde RF-12.

Estado:

- **pendiente:** no hay código que lo cumpla.
- **web:** la pantalla existe con datos simulados (`VITE_USE_MOCKS=true`) y falta el backend.
- **api:** implementado en el core y la API con sus pruebas (y en la web, si tiene pantalla);
  falta probarlo de punta a punta con el nodo real.
- **hecho:** implementado y con pruebas de punta a punta.

Cuando un PR cambia un estado, actualiza esta tabla en el mismo PR.

## Requisitos funcionales

| ID | Requisito | Dónde se implementa | Estado |
|---|---|---|---|
| RF-01 | Autenticar usuarios | Dominio `auth`, `POST /auth/login`, `/login` | api |
| RF-02 | Cerrar sesión | Web (descarta el token) | web |
| RF-03 | Administrar usuarios | Dominio `auth`, `/users`, Sistema › Usuarios | api |
| RF-04 | Capturar variables del cultivo | [`firmware/sensor-node`](../../firmware/sensor-node/README.md) | pendiente (el firmware oficial mide y publica; falta probarlo en la placa) |
| RF-05 | Transmitir telemetría por MQTT | Firmware, `contracts/schemas/telemetry.v2.json`, ingestor | pendiente (el ingestor valida y guarda y el firmware publica `telemetry.v2`; falta la prueba de punta a punta con la placa) |
| RF-06 | Obtener información climática | `integrations/weather.py`, dominio `weather` | api |
| RF-07 | Almacenar información | Modelos y migraciones del core ([modelo de datos](../arquitectura/modelo-datos.md)) | api |
| RF-08 | Consultar el estado actual | Consola «Finca», `/devices`, `/weather/today`, `/irrigation` | api |
| RF-09 | Gráficos y estadísticas | Histórico, `/telemetry/history` | api (el pH se ve en Registro de pH, no en el histórico) |
| RF-10 | Reportes | Dominio `reports`, `/reports`, `GET /reports/{report_id}/csv` | api (CSV con botón en el detalle; el PDF sale de imprimir desde el navegador) |
| RF-11 | Gestión predictiva del riego | `ml/`, `services/inference`, dominio `irrigation`, Análisis | api (sin un modelo cargado, la inferencia responde 503) |
| RF-12 | Alertas por umbrales | Dominio `alerts`, `/alerts` | api |
| RF-13 | Controlar el riego | Dominio `irrigation`, ingestor, firmware | api (el firmware todavía no ejecuta las órdenes con el relé) |
| RF-14 | Registrar el consumo de agua (estimado; caudalímetro opcional) | Dominio `irrigation` (`nominal_flow_lpm`) | api (litros estimados con el caudal nominal) |
| RF-15 | Riego manual y modo automático | Riego, dominio `irrigation` | api (la web, la API y el core limitan de 1 a 60 min) |
| RF-16 | Corte de seguridad | Firmware y dominio `irrigation` | pendiente (el core guarda `end_reason` y alerta; el firmware todavía no ejecuta las órdenes con el relé) |
| RF-17 | Historial de riegos | Riego, `GET /irrigation/commands` | api |
| RF-18 | Gestión de finca y nodos | Nodos y finca, dominio `devices` | api (alta y edición en Sistema › Fincas y nodos) |
| RF-19 | Registro manual de pH | Registro de pH, `/telemetry/manual-readings` | api |
| RF-20 | Configurar umbrales sin código | `PATCH /irrigation/nodes/{node_id}/settings` | api (sin pantalla) |
| RF-21 | Validar lecturas y supervisar nodos | Ingestor, dominios `telemetry` y `alerts` | api |
| RF-22 | Exportar datasets | Dominio `irrigation`, `GET /datasets/irrigation`, Histórico | api |

## Requisitos no funcionales

| ID | Requisito | Cómo se valida | Estado |
|---|---|---|---|
| RNF-01 | Exactitud del modelo | Reporte de evaluación en `ml/reports/` con datos reales | pendiente |
| RNF-02 | Calidad de clasificación | Igual que RNF-01 | pendiente |
| RNF-03 | Confiabilidad de transmisión | Huecos en `seq` durante una sesión de prueba | pendiente |
| RNF-04 | Latencia de alertas | Tiempo entre la lectura y la alerta en la web | pendiente |
| RNF-05 | Confiabilidad del control de riego | Órdenes con ack frente a órdenes enviadas | pendiente |
| RNF-06 | Seguridad de comunicación | Pruebas de autorización de la API; TLS en el despliegue | pendiente |
| RNF-07 | Interoperabilidad | Validación contra `contracts/` en el ingestor y en las pruebas | pendiente |
| RNF-08 | Persistencia | Política de retención de la base de datos | pendiente |
| RNF-09 | Usabilidad | Prueba SUS con usuarios | pendiente |
| RNF-10 | Modularidad | Capas de [`AGENTS.md`](../../AGENTS.md) y ADR 0003 | pendiente (la frontera existe, falta probarla con el modelo real) |
| RNF-11 | Frecuencia de muestreo | Intervalo entre `ts` consecutivos de un nodo | pendiente |
| RNF-12 | Operación continua | Prueba de 72 h con el prototipo | pendiente |
| RNF-13 | Tolerancia a desconexiones | Cortar el Wi-Fi y contar las lecturas reenviadas | pendiente |
| RNF-14 | Seguridad eléctrica | Pruebas nativas del firmware y prueba con el nodo armado | pendiente |
| RNF-15 | Rendimiento web | Tiempo de carga del histórico de 30 días con la API real | pendiente |
| RNF-16 | Diseño adaptable | Revisión a 390 px | web |
| RNF-17 | Datos personales | Política de `apps/web/src/features/legal/` | web |
| RNF-18 | Consumo del nodo | Medición con multímetro del nodo armado | pendiente |
| RNF-19 | Disponibilidad | Chequeo de salud cada minuto durante la prueba de 72 h | pendiente |

RNF-01 a RNF-05, RNF-12, RNF-18 y RNF-19 se miden con el prototipo y datos reales. Las
pruebas automáticas comprueban que el sistema **registra** lo necesario para medirlos, pero
no reemplazan esa medición.

Dónde aparece cada caso de uso en la interfaz:
[`diseno/README.md`](../diseno/README.md#casos-de-uso-en-la-interfaz).
