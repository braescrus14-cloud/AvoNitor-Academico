# AvoNitor — Modelo de datos PostgreSQL

## 1. Alcance y fuentes de referencia

Diseño lógico para la aplicación AvoNitor. Incluye fincas, lotes, cultivos, dispositivos ESP32, telemetría, lecturas manuales de pH, clima, recomendaciones binarias de IA, riego (también el hecho a mano fuera del sistema), alertas, usuarios, reportes, bombas y nivel del agua, y el levantamiento de la finca. El pH no tiene sensor en el nodo: se anota a mano desde la web (`/telemetry/manual-readings`).

**Fuentes contractuales:** `docs/arquitectura/dominios.md`, `contracts/mqtt-topics.md`, `contracts/schemas/{telemetry.v2,node-status.v1,irrigation-command.v1}.json`, `docs/diseno/datos-api.md` y `ml/configs/irrigation.yaml`. **Documento complementario:** `umbrales.md`, con la misma escala ADC de 12 bits (0–4095) para el suelo (la luz del nodo es digital: hay luz o no). La versión final de contratos y maquetas puede evolucionar mediante sus propios procedimientos de aprobación.

El diccionario es un diseño lógico y **no es DDL para ejecutar**. Los ejemplos de datos de API son simulados; no representan mediciones verificadas.

## 2. Dominios y propiedad de datos

| Dominio | Tablas propias | Cantidad |
|---|---|---|
| auth | `roles`, `users`, `farm_users` | 3 |
| farms | `farms`, `plots`, `crops`, `farm_features` | 4 |
| devices | `nodes`, `sensors`, `sensor_status`, `actuators`, `node_status` | 5 |
| telemetry | `telemetry_readings`, `rejected_readings`, `manual_readings` | 3 |
| weather | `weather_records`, `weather_service_checks` | 2 |
| irrigation | `ai_models`, `recommendations`, `irrigation_node_settings`, `irrigation_commands`, `irrigation_command_events`, `hand_waterings` | 6 |
| alerts | `alert_rules`, `alerts` | 2 |
| reports | `reports`, `report_nodes` | 2 |
| water | `pumps`, `pump_nodes`, `water_level_readings` | 3 |


**Total: 30 tablas, 9 dominios.** `pests` y `diseases` permanecen futuros.

## 3. Convenciones

- Identificadores de entidades `UUID`; alta escritura `BIGINT GENERATED ALWAYS AS IDENTITY` cuando corresponde; identificadores MQTT separados de UUID internos.

- Todos los **instantes** en `TIMESTAMPTZ` y procesados en UTC; `planted_at` es `DATE` porque representa fecha civil. `created_at`, `updated_at` y fechas de recepción no se deben confundir con `observed_at`.

- `PK` y `UNIQUE` ya crean índices; no agregar índices duplicados. Las FK no crean automáticamente índices en la tabla referenciante.

- `NULL` significa ausencia de medición, no cero. Un campo calibrado no equivale al ADC crudo. `JSONB` se reserva para estructuras extensibles y entradas/salidas de ML.

- Los campos con `CHECK` expresan reglas lógicas propuestas; no son migraciones. Los campos `updated_at` deben actualizarse por aplicación o mecanismo aprobado.

- Las dependencias entre dominios se realizan vía `service.py`, nunca importando `models` ni `repository` de otro dominio. Las claves foráneas interdominio se gestionarán en un orden de migraciones coordinado posteriormente.

## 4. Diagrama entidad-relación

### 4.1. Diagrama integral (Mermaid)

```mermaid
erDiagram
    direction TB
    ROLES ||--o{ USERS : asigna
    USERS ||--o{ FARM_USERS : participa
    FARMS ||--o{ FARM_USERS : autoriza
    FARMS ||--o{ PLOTS : contiene
    PLOTS ||--o{ CROPS : cultiva
    FARMS ||--o{ FARM_FEATURES : levanta
    PLOTS |o--o{ FARM_FEATURES : contiene
    FARMS ||--o{ NODES : tiene
    PLOTS ||--o{ NODES : ubica
    NODES ||--o{ SENSORS : incorpora
    SENSORS ||--o| SENSOR_STATUS : presenta
    NODES ||--o{ ACTUATORS : controla
    NODES ||--o| NODE_STATUS : reporta
    NODES ||--o{ TELEMETRY_READINGS : envia
    NODES |o--o{ REJECTED_READINGS : descarta
    FARMS ||--o{ MANUAL_READINGS : registra
    PLOTS |o--o{ MANUAL_READINGS : muestrea
    NODES |o--o{ MANUAL_READINGS : asocia
    USERS ||--o{ MANUAL_READINGS : anota
    NODES ||--o{ HAND_WATERINGS : riega_a_mano
    USERS ||--o{ HAND_WATERINGS : anota
    FARMS ||--o{ WEATHER_RECORDS : consulta
    AI_MODELS |o--o{ RECOMMENDATIONS : genera
    NODES ||--o{ RECOMMENDATIONS : analiza
    NODES ||--o| IRRIGATION_NODE_SETTINGS : configura
    USERS |o--o{ IRRIGATION_NODE_SETTINGS : ajusta
    NODES ||--o{ IRRIGATION_COMMANDS : recibe
    RECOMMENDATIONS |o--o{ IRRIGATION_COMMANDS : origina
    USERS |o--o{ IRRIGATION_COMMANDS : solicita
    IRRIGATION_COMMANDS ||--o{ IRRIGATION_COMMAND_EVENTS : recibe
    FARMS |o--o{ ALERT_RULES : define
    NODES |o--o{ ALERT_RULES : especifica
    ALERT_RULES |o--o{ ALERTS : dispara
    FARMS ||--o{ ALERTS : presenta
    NODES |o--o{ ALERTS : genera
    IRRIGATION_COMMANDS |o--o{ ALERTS : corta
    USERS ||--o{ REPORTS : crea
    REPORTS ||--o{ REPORT_NODES : incluye
    NODES ||--o{ REPORT_NODES : aparece
    ROLES {
        uuid id PK
        varchar name
        varchar description
    }
    USERS {
        uuid id PK
        uuid role_id FK
        varchar name
        varchar email
        varchar status
    }
    FARM_USERS {
        uuid user_id PK, FK
        uuid farm_id PK, FK
        timestamptz assigned_at
    }
    FARMS {
        uuid id PK
        varchar mqtt_farm_id
        varchar name
        varchar municipality
    }
    PLOTS {
        uuid id PK
        uuid farm_id FK
        varchar name
        numeric area_ha
        timestamptz created_at
    }
    CROPS {
        uuid id PK
        uuid plot_id FK
        varchar variety
        date planted_at
        timestamptz created_at
    }
    FARM_FEATURES {
        uuid id PK
        uuid farm_id FK
        uuid plot_id FK
        varchar kind
        varchar name
        jsonb geometry
        jsonb properties
        numeric accuracy_m
        timestamptz captured_at
    }
    NODES {
        uuid id PK
        uuid farm_id FK
        uuid plot_id FK
        varchar mqtt_node_id
        varchar name
    }
    SENSORS {
        uuid id PK
        uuid node_id FK
        varchar sensor_key
        varchar sensor_type
        varchar model
    }
    SENSOR_STATUS {
        uuid sensor_id PK, FK
        varchar status
        timestamptz last_seen_at
        numeric last_value
    }
    ACTUATORS {
        uuid id PK
        uuid node_id FK
        varchar actuator_key
        varchar name
        varchar actuator_type
    }
    NODE_STATUS {
        uuid node_id PK, FK
        boolean online
        varchar firmware_version
        bigint uptime_s
    }
    TELEMETRY_READINGS {
        bigint id PK
        uuid node_id FK
        timestamptz observed_at
        timestamptz received_at
        bigint seq
    }
    REJECTED_READINGS {
        bigint id PK
        uuid node_id FK
        varchar mqtt_node_id
        varchar reason
        timestamptz received_at
    }
    MANUAL_READINGS {
        bigint id PK
        uuid farm_id FK
        uuid plot_id FK
        uuid node_id FK
        uuid recorded_by FK
        varchar variable
        numeric value
        timestamptz measured_at
    }
    HAND_WATERINGS {
        bigint id PK
        uuid farm_id FK
        uuid node_id FK
        uuid recorded_by FK
        timestamptz watered_at
        smallint duration_min
        numeric water_l
    }
    WEATHER_RECORDS {
        uuid id PK
        uuid farm_id FK
        varchar record_type
        numeric temperature_c
        numeric air_humidity_pct
    }
    WEATHER_SERVICE_CHECKS {
        bigint id PK
        varchar provider
        timestamptz checked_at
        varchar status
    }
    AI_MODELS {
        uuid id PK
        varchar name
        varchar version
        varchar algorithm
        numeric threshold
    }
    RECOMMENDATIONS {
        uuid id PK
        uuid node_id FK
        uuid model_id FK
        boolean irrigation_recommended
        numeric probability
        jsonb inputs
        varchar trigger
    }
    IRRIGATION_NODE_SETTINGS {
        uuid node_id PK, FK
        boolean automatic_mode
        integer max_duration_s
        numeric soil_moisture_trigger_pct
        integer read_interval_s
        numeric nominal_flow_lpm
        uuid updated_by FK
    }
    IRRIGATION_COMMANDS {
        uuid command_id PK
        uuid node_id FK
        uuid recommendation_id FK
        uuid requested_by FK
        varchar action
        integer duration_s
        varchar origin
        timestamptz finished_at
        varchar end_reason
    }
    IRRIGATION_COMMAND_EVENTS {
        uuid id PK
        uuid command_id FK
        varchar status
        varchar detail
        timestamptz received_at
    }
    ALERT_RULES {
        uuid id PK
        uuid farm_id FK
        uuid node_id FK
        varchar name
        varchar metric_key
        varchar operator
    }
    ALERTS {
        uuid id PK
        uuid farm_id FK
        uuid node_id FK
        uuid rule_id FK
        uuid command_id FK
        varchar title
        text description
        varchar severity
    }
    REPORTS {
        uuid id PK
        uuid created_by FK
        varchar title
        timestamptz from_at
        timestamptz to_at
    }
    REPORT_NODES {
        uuid report_id PK, FK
        uuid node_id PK, FK
    }
```

**Cardinalidad:** relaciones entre módulos son vínculos lógicos de datos, no permisos de importación entre paquetes. Las relaciones opcionales son `ai_models → recommendations` (una recomendación sin modelo es la que no pudo consultar la inferencia), `recommendations → irrigation_commands`, `users → irrigation_commands`, `alert_rules → alerts`, `nodes → alerts`, `farms → alert_rules`, `nodes → alert_rules`, `plots`/`nodes → manual_readings`, `nodes → rejected_readings` (una lectura de un nodo sin registrar no tiene nodo), `users → irrigation_node_settings` (último ajuste) e `irrigation_commands → alerts` (alerta de un corte de seguridad). El diseño físico de FK respetará su nulabilidad.

### 4.2. Vista de captura de datos y uso

```mermaid
erDiagram
  FARMS ||--o{ PLOTS : tiene
  PLOTS ||--o{ NODES : ubica
  NODES ||--o{ SENSORS : integra
  SENSORS ||--o| SENSOR_STATUS : salud
  NODES ||--o{ TELEMETRY_READINGS : lecturas
  NODES |o--o{ REJECTED_READINGS : descartes
  FARMS ||--o{ WEATHER_RECORDS : clima
  NODES ||--o{ RECOMMENDATIONS : predicciones
  AI_MODELS |o--o{ RECOMMENDATIONS : version
  NODES ||--o{ IRRIGATION_COMMANDS : acciones
  IRRIGATION_COMMANDS ||--o{ IRRIGATION_COMMAND_EVENTS : ack
```

## 5. Diccionario de datos por dominio

### Dominio `auth`

#### `roles`

Roles globales del sistema. **Propietario:** `auth`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| name | VARCHAR(20) | NOT NULL, UNIQUE, CHECK IN (farmer,admin,technician) | Código del rol |
| description | VARCHAR(200) | NULL | Descripción |


**Índices:** UNIQUE(name).

#### `users`

Usuarios de la plataforma e invitaciones. **Propietario:** `auth`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| role_id | UUID | NOT NULL, FK → roles.id | Rol |
| name | VARCHAR(150) | NOT NULL | Nombre visible |
| email | VARCHAR(254) | NOT NULL | Correo |
| status | VARCHAR(12) | NOT NULL, DEFAULT invited, CHECK active/invited/disabled | Estado |
| password_hash | VARCHAR(255) | NULL | Hash; en `invited` es el de la contraseña temporal |
| last_login_at | TIMESTAMPTZ | NULL | Último acceso |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Alta |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Actualización |


**Índices:** UNIQUE INDEX lower(email); INDEX(role_id).

**Notas:** CHECK (status <> 'active' OR password_hash IS NOT NULL) (`ck_users_active_password`): no hay autenticación externa, así que todo usuario activo tiene contraseña local. No se guardan contraseñas en claro: `password_hash` es scrypt con sus parámetros (§12). Los roles son fijos (`farmer`, `admin` y `technician` [PROVISIONAL]) y el servicio los crea la primera vez que hacen falta. `admin` y `technician` ven todas las fincas sin filas en `farm_users`; un `farmer` necesita al menos una. Estados (§12): `invited` tiene la contraseña temporal del administrador y debe cambiarla; `active` ya la cambió; `disabled` es un usuario borrado que tenía historial, sin contraseña y sin acceso.

#### `farm_users`

Acceso de usuarios a fincas. **Propietario:** `auth`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| user_id | UUID | PK compuesta, FK → users.id | Usuario |
| farm_id | UUID | PK compuesta, FK → farms.id | Finca |
| assigned_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Asignación |


**Índices:** PK(user_id,farm_id); INDEX(farm_id,user_id).

### Dominio `farms`

#### `farms`

Fincas y ubicación para Open-Meteo. **Propietario:** `farms`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | ID interno |
| mqtt_farm_id | VARCHAR(40) | NOT NULL, UNIQUE | Identificador MQTT/API |
| name | VARCHAR(120) | NOT NULL | Nombre |
| municipality | VARCHAR(120) | NOT NULL | Municipio y departamento |
| latitude | NUMERIC(9,6) | NOT NULL, CHECK -90..90 | Latitud |
| longitude | NUMERIC(9,6) | NOT NULL, CHECK -180..180 | Longitud |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Alta |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Actualización |


**Índices:** UNIQUE(mqtt_farm_id).

**Notas:** La API expone mqtt_farm_id como id de finca; UUID solo es clave interna.

#### `plots`

Lotes de cada finca. **Propietario:** `farms`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| farm_id | UUID | NOT NULL, FK → farms.id | Finca |
| name | VARCHAR(100) | NOT NULL | Nombre del lote |
| area_ha | NUMERIC(10,2) | NULL, CHECK > 0 | Área en hectáreas |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Alta |


**Índices:** UNIQUE(farm_id,name); UNIQUE(id,farm_id) para FK compuesta desde nodes.

#### `crops`

Variedades por lote. **Propietario:** `farms`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| plot_id | UUID | NOT NULL, FK → plots.id | Lote |
| variety | VARCHAR(50) | NOT NULL | Hass, Lorena, criollo u otras |
| planted_at | DATE | NULL | Fecha de siembra |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Alta |


**Índices:** INDEX(plot_id).

#### `farm_features`

Elementos del levantamiento de la finca con el GPS del celular ([ADR 0012](decisiones/0012-levantamiento-y-geometria-de-la-finca.md)). **Propietario:** `farms`. La figura la valida y la mide el core (`domains/farms/geometry.py` y `features.py`); el área, el largo y las advertencias se calculan al leer y no se guardan, salvo el área del contorno de un lote, que se copia a `plots.area_ha`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| farm_id | UUID | NOT NULL, FK → farms.id | Finca |
| plot_id | UUID | NULL, FK (plot_id, farm_id) → plots(id, farm_id) ON DELETE CASCADE; NOT NULL si `kind = 'plot'`, NULL si `kind = 'boundary'` | Lote al que pertenece, de la misma finca |
| node_id | UUID | NULL, FK (node_id, farm_id) → nodes(id, farm_id); solo si `kind = 'node_site'` | Nodo que va en ese sitio, de la misma finca. El sitio queda en el lote del nodo: si se sale de su contorno, lo advierte |
| kind | VARCHAR(20) | NOT NULL, CHECK boundary, plot, water_source, main_line, lateral_line, valve, tree_row, tree, node_site, landmark | Tipo de elemento |
| name | VARCHAR(100) | NULL | Nombre que le da quien levanta |
| geometry | JSONB | NOT NULL | GeoJSON `Point`, `LineString` o `Polygon` en [longitud, latitud] WGS84 |
| properties | JSONB | NOT NULL | Lo propio del tipo: `spacing_m`, `diameter_mm`, `flow_lph` y notas cortas |
| accuracy_m | NUMERIC(6,2) | NULL, CHECK >= 0 | Peor precisión del GPS entre sus puntos |
| captured_at | TIMESTAMPTZ | NULL | Cuándo se tomó en campo |
| created_at / updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Alta y último cambio |

**Índices:** INDEX(farm_id,kind); UNIQUE(farm_id) WHERE kind = 'boundary' (un lindero por finca); UNIQUE(plot_id) WHERE kind = 'plot' (un contorno por lote); UNIQUE(node_id) WHERE node_id IS NOT NULL (un sitio por nodo).

### Dominio `devices`

#### `nodes`

Nodos ESP32 con geolocalización y vínculo al lote. **Propietario:** `devices`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | ID interno |
| farm_id | UUID | NOT NULL, FK → farms.id | Finca |
| plot_id | UUID | NOT NULL | Lote: FK compuesta (plot_id,farm_id) → plots(id,farm_id) |
| mqtt_node_id | VARCHAR(40) | NOT NULL | Identificador MQTT |
| name | VARCHAR(100) | NOT NULL | Nombre |
| latitude | NUMERIC(9,6) | NULL, CHECK -90..90 | Latitud del nodo |
| longitude | NUMERIC(9,6) | NULL, CHECK -180..180 | Longitud del nodo |
| is_active | BOOLEAN | NOT NULL, DEFAULT true | Habilitado |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Alta |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Actualización |


**Índices:** UNIQUE(farm_id,mqtt_node_id); UNIQUE(id,farm_id) para las FK compuestas desde alerts, alert_rules, manual_readings, hand_waterings y farm_features; INDEX(plot_id,farm_id).

**Notas:** Los dos campos de coordenadas deben ser nulos juntos o informarse ambos. FK compuesta evita asignar un nodo a un lote de otra finca.

#### `sensors`

Inventario de sensores. **Propietario:** `devices`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| node_id | UUID | NOT NULL, FK → nodes.id | Nodo |
| sensor_key | VARCHAR(80) | NOT NULL | Clave lógica |
| sensor_type | VARCHAR(50) | NOT NULL | Tipo |
| model | VARCHAR(80) | NULL | Modelo físico |
| unit | VARCHAR(20) | NOT NULL | Unidad |
| is_active | BOOLEAN | NOT NULL, DEFAULT true | Habilitado |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Alta |


**Índices:** UNIQUE(node_id,sensor_key).

**Notas:** Es el **kit del nodo** que define el administrador (`DeviceService.set_kit`) con
los modelos del catálogo `domains/devices/kit.py` (YL-100, DHT22, LDR, con sus
especificaciones). `sensor_key` es la clave del componente (`soil`, `air`, `light`) y se
numera si hay varias unidades (`soil_1`, `soil_2`); `unit` y `sensor_type` salen del
catálogo. Un sensor que sale del kit queda `is_active = false`, no se borra, porque
`sensor_status` puede apuntarle. Un nodo sin filas activas usa el kit de fábrica del
firmware (`kit.DEFAULT_KIT`). La salud de Sistema › Sensores todavía sale del equipo fijo de
`hardware.py`, no de esta tabla.

#### `sensor_status`

Estado actual por sensor para Sistema › Sensores. **Propietario:** `devices`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| sensor_id | UUID | PK, FK → sensors.id | Sensor |
| status | VARCHAR(12) | NOT NULL, CHECK ok/no_data/offline/planned | Salud |
| last_seen_at | TIMESTAMPTZ | NULL | Último dato válido |
| last_value | NUMERIC(14,4) | NULL | Última medición si corresponde |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Cambio de estado |


**Índices:** PK(sensor_id).

**Notas:** Estado actual para consultas rápidas, sin histórico por sensor. Lo escribe `devices`; las métricas que salen del histórico (`readings_last_hour`, `packet_loss_pct`) las calcula `telemetry` y `devices` las pide a `telemetry.service` al armar `GET /system/sensors`.

#### `actuators`

Relés, bombas y válvulas registrados. **Propietario:** `devices`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| node_id | UUID | NOT NULL, FK → nodes.id | Nodo |
| actuator_key | VARCHAR(60) | NOT NULL | Clave lógica |
| name | VARCHAR(100) | NOT NULL | Nombre |
| actuator_type | VARCHAR(50) | NOT NULL | Tipo |
| is_active | BOOLEAN | NOT NULL, DEFAULT true | Habilitado |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Alta |


**Índices:** UNIQUE(node_id,actuator_key).

#### `node_status`

Último estado MQTT del nodo. **Propietario:** `devices`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| node_id | UUID | PK, FK → nodes.id | Nodo |
| online | BOOLEAN | NOT NULL | Conectado |
| firmware_version | VARCHAR(50) | NULL | Firmware |
| uptime_s | BIGINT | NULL, CHECK >= 0 | Uptime |
| valve_open | BOOLEAN | NULL | Estado del actuador según firmware |
| observed_at | TIMESTAMPTZ | NULL | ts comunicado |
| received_at | TIMESTAMPTZ | NOT NULL | Recepción API |


**Índices:** PK(node_id).

**Notas:** El LWT puede comunicar solo online=false. last_seen_at de la API se calcula desde recepciones válidas; no atribuir rssi_dbm al contrato status: procede de telemetry.

### Dominio `telemetry`

#### `telemetry_readings`

Una fila por mensaje de telemetría validado. **Propietario:** `telemetry`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | BIGINT GENERATED ALWAYS AS IDENTITY | PK | ID de escritura |
| node_id | UUID | NOT NULL, FK → nodes.id | Nodo |
| observed_at | TIMESTAMPTZ | NOT NULL | ts del sensor |
| received_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Recepción |
| seq | BIGINT | NULL, CHECK >= 0 | Secuencia que se reinicia |
| soil_moisture_pct | NUMERIC(5,2) | NULL, CHECK 0..100 | Humedad relativa calibrada; con `soil_calibrations` del nodo la calcula el core desde `soil_adc_raw` (ADR 0015) |
| soil_adc_raw | SMALLINT | NULL, CHECK 0..4095 | Crudo del YL-100 (GPIO34, ADC1, 12 bits) del que sale el % |
| air_temperature_c | NUMERIC(5,2) | NULL, CHECK -20..60 | Temperatura °C |
| air_humidity_pct | NUMERIC(5,2) | NULL, CHECK 0..100 | Humedad ambiental |
| light_detected | BOOLEAN | NULL | Salida digital DO de la LDR (GPIO16): TRUE = hay luz |
| sensors | JSONB | NULL | Sensores adicionales por clave |
| battery_v | NUMERIC(6,3) | NULL, CHECK >= 0 | Batería |
| rssi_dbm | INTEGER | NULL | Wi-Fi |
| schema_version | VARCHAR(30) | NOT NULL | telemetry.v2 |


**Índices:** INDEX(node_id,observed_at DESC); INDEX(observed_at) opcional según volumen.

**Notas:** `soil_adc_raw` se guarda junto a `soil_moisture_pct` para poder recalcular el % si cambia la calibración (hoy ADC_SECO=4095 y ADC_HUMEDO=1639, medidos con el firmware v1.5); ambos llegan en `telemetry.v2`. La luz se guarda tal como la entrega el nodo, `light_detected` (hay luz o no): el sensor no mide lux ni da un ADC de luz.

#### `rejected_readings`

Mensajes de telemetría descartados y por qué (RF-21). No copia el mensaje completo: guarda lo justo para saber qué nodo falló, cuándo y en qué campo. **Propietario:** `telemetry`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | BIGINT GENERATED ALWAYS AS IDENTITY | PK | ID de escritura |
| node_id | UUID | NULL, FK → nodes.id | Nodo, si el tópico corresponde a uno registrado |
| mqtt_farm_id | VARCHAR(40) | NOT NULL | `{farm}` del tópico, tal como llegó |
| mqtt_node_id | VARCHAR(40) | NOT NULL | `{node}` del tópico, tal como llegó |
| received_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Recepción |
| observed_at | TIMESTAMPTZ | NULL | `ts` del mensaje, si se pudo leer |
| reason | VARCHAR(20) | NOT NULL, CHECK IN (invalid_json, schema_mismatch, out_of_range, unknown_node, node_mismatch) | Motivo del descarte |
| field | VARCHAR(80) | NULL | Campo que falló (p. ej. `readings.air_temperature_c`) |
| detail | VARCHAR(300) | NULL | Mensaje del validador, hasta 300 caracteres |
| schema_version | VARCHAR(30) | NULL | `schema` del mensaje, si venía |


**Índices:** INDEX(node_id,received_at DESC); INDEX(mqtt_farm_id,mqtt_node_id,received_at DESC) para los nodos sin registrar.

**Notas:** `out_of_range` es una lectura fuera del rango físico de `telemetry.v2` (el `CHECK` de `telemetry_readings` es la segunda barrera); `node_mismatch`, un `node_id` del mensaje distinto del `{node}` del tópico; `unknown_node`, un tópico sin nodo registrado (por eso `node_id` es NULL). Un tópico cuyo `{farm}` o `{node}` no cumple el patrón del contrato (`^[a-z0-9-]{3,40}$`) no cabe aquí: el ingestor lo descarta y solo lo registra en su log. [PROPUESTO] Sistema › Sensores puede mostrar de aquí cuántas lecturas descartó cada nodo y por qué (hoy `GET /system/sensors` no lo incluye). Los mensajes de un nodo no llevan secretos, pero `detail` tampoco copia el mensaje: solo el error. Retención propuesta de 90 días, más corta que la de las lecturas válidas porque solo sirve para diagnosticar [POR CONFIRMAR].

#### `soil_calibrations`

La calibración de la sonda del suelo de un nodo (ADR 0015). Un nodo sin fila usa la de fábrica
del firmware (4095 seco, 1639 mojado). **Propietario:** `telemetry`. RLS activo.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| node_id | UUID | PK, FK → nodes.id ON DELETE CASCADE | Nodo |
| dry_adc | SMALLINT | NOT NULL, CHECK ≤ 4095 | ADC con la sonda seca (0 %) |
| wet_adc | SMALLINT | NOT NULL, CHECK ≥ 0, dry_adc − wet_adc ≥ 500 | ADC con la sonda mojada (100 %) |
| source | VARCHAR(10) | NOT NULL, CHECK IN (auto, manual) | `auto`: la ajustó el sistema; `manual`: una persona, y el sistema ya no la toca |
| updated_by | UUID | NULL, FK → users.id ON DELETE SET NULL, índice | Quién la cambió a mano |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Último cambio |

Al cambiarla se recalcula `soil_moisture_pct` de las lecturas guardadas del nodo que traen
`soil_adc_raw`. El ajuste automático corre con la recomendación programada y solo baja `wet_adc`.

#### `manual_readings`

Lecturas que una persona anota a mano; hoy solo pH del suelo. **Propietario:** `telemetry`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | BIGINT GENERATED ALWAYS AS IDENTITY | PK | `id` de la API |
| farm_id | UUID | NOT NULL, FK → farms.id | Finca de la muestra |
| plot_id | UUID | NULL | Lote: FK compuesta (plot_id,farm_id) → plots(id,farm_id) |
| node_id | UUID | NULL | Nodo cercano: FK compuesta (node_id,farm_id) → nodes(id,farm_id) |
| variable | VARCHAR(20) | NOT NULL, DEFAULT soil_ph, CHECK IN (soil_ph) | `variable` de la API |
| value | NUMERIC(4,2) | NOT NULL, CHECK 0..14 | Valor de pH |
| measured_at | TIMESTAMPTZ | NOT NULL | Momento de la toma |
| recorded_by | UUID | NOT NULL, FK → users.id ON DELETE RESTRICT | Quien la anotó; la API muestra su nombre como `created_by` |
| notes | VARCHAR(200) | NULL | Observaciones (`notes` ≤ 200) |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Registro |


**Índices:** INDEX(farm_id,variable,measured_at DESC); INDEX(node_id,measured_at DESC) WHERE node_id IS NOT NULL; INDEX(recorded_by).

**Notas:** Coincide con `GET/POST /telemetry/manual-readings` de `datos-api.md` (`node_id`, `variable`, `value`, `measured_at`, `notes`, `created_by`). Que `measured_at` no sea futura lo valida el servicio, no un CHECK (`now()` no es inmutable). Las lecturas manuales no se mezclan con `telemetry_readings`: son escasas y no llegan por MQTT. [POR CONFIRMAR] la petición de la API solo trae `node_id`; si se anota sin nodo, la API tendrá que recibir `farm_id`.

### Dominio `weather`

#### `weather_records`

Observaciones y pronósticos externos por finca. **Propietario:** `weather`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| farm_id | UUID | NOT NULL, FK → farms.id | Finca |
| record_type | VARCHAR(12) | NOT NULL, CHECK observation/forecast | Tipo |
| temperature_c | NUMERIC(5,2) | NULL | Temperatura |
| air_humidity_pct | NUMERIC(5,2) | NULL, CHECK 0..100 | Humedad |
| precipitation_mm | NUMERIC(8,2) | NULL, CHECK >= 0 | Lluvia (mm) |
| precipitation_probability_pct | NUMERIC(5,2) | NULL, CHECK 0..100 | Probabilidad (%) |
| wind_speed_ms | NUMERIC(7,2) | NULL, CHECK >= 0 | Viento |
| et0_mm | NUMERIC(6,2) | NULL, CHECK >= 0 | Evapotranspiración de referencia FAO-56 de la hora (mm, `et0_fao_evapotranspiration` de Open-Meteo) |
| source | VARCHAR(100) | NOT NULL | Proveedor |
| observed_at | TIMESTAMPTZ | NOT NULL | Instante válido del dato/pronóstico |
| forecast_issued_at | TIMESTAMPTZ | NULL | Emisión del pronóstico |
| forecast_horizon_h | INTEGER | NULL, CHECK >= 0 | Horizonte en horas |
| fetched_at | TIMESTAMPTZ | NOT NULL | Obtención por servicio |


**Índices:** INDEX(farm_id,observed_at DESC); INDEX(farm_id,record_type,observed_at DESC); UNIQUE INDEX(farm_id,source,observed_at) WHERE record_type = 'observation' y UNIQUE INDEX(farm_id,source,forecast_issued_at,observed_at) WHERE record_type = 'forecast', para que un sondeo repetido no duplique filas (dos índices parciales porque `forecast_issued_at` es NULL en observaciones y los NULL no chocan en un UNIQUE).

**Notas:** CHECK: para record_type=forecast exigir forecast_issued_at y forecast_horizon_h; para observation ambos NULL. Consistencia de horizonte con observed_at debe validar core si lo requiere. **Retención (P-30) [PROVISIONAL]:** `avonitor-refresh-weather` borra cada hora los pronósticos emitidos hace más de `WEATHER_FORECAST_RETENTION_DAYS` días (90 por defecto; 0 los conserva todos). El core solo lee el último pronóstico vigente y `ml/` entrena con su propio clima descargado. Las observaciones no se borran.

**Cómo se llena** (`WeatherService.refresh`): cada consulta a Open-Meteo trae el clima por hora de los 3 días anteriores (las 72 h de lluvia y ET0 del modelo de riego) y de los dos siguientes. Si la última observación guardada de la finca es más vieja, o la finca no tiene ninguna, pide los días que falten hasta 30 (la historia que usa `hours_since_rain`), así que una consulta que falla o unos días sin consultar no dejan huecos. `observed_at` es el **final** de la hora que resume el proveedor (la fila de las 14:00 es la lluvia de 13:00 a 14:00). Las horas ya cumplidas se guardan como `observation` y se corrigen en la siguiente consulta si el proveedor las cambia; son el modelo de Open-Meteo, no una estación. Las futuras, hasta 27 h (las 24 h que suma el riego más las 3 h que puede tener el pronóstico con el que decide), se guardan como `forecast` con `forecast_issued_at` = momento de la consulta y `forecast_horizon_h` redondeado hacia arriba. Así la inferencia y el reentrenamiento pueden usar el pronóstico que estaba vigente en su momento.

#### `weather_service_checks`

Salud de proveedor climático (Open-Meteo). **Propietario:** `weather`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | BIGINT GENERATED ALWAYS AS IDENTITY | PK | Identificador |
| provider | VARCHAR(80) | NOT NULL | Proveedor |
| checked_at | TIMESTAMPTZ | NOT NULL | Fecha del chequeo |
| status | VARCHAR(8) | NOT NULL, CHECK ok/error | Resultado |
| latency_ms | INTEGER | NULL, CHECK >= 0 | Latencia |
| detail | VARCHAR(300) | NULL | Diagnóstico |


**Índices:** INDEX(provider,checked_at DESC).

**Notas:** GET /system/weather-service calcula última consulta exitosa y success_rate_24h_pct desde los registros; no se requiere guardar ambos totales duplicados.

### Dominio `irrigation`

#### `ai_models`

Versiones inmutables de modelos predictivos. **Propietario:** `irrigation`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| name | VARCHAR(100) | NOT NULL | Nombre |
| version | VARCHAR(60) | NOT NULL | Versión |
| algorithm | VARCHAR(100) | NOT NULL | Árbol de decisión / Random Forest |
| trained_at | TIMESTAMPTZ | NULL | Entrenamiento |
| features | JSONB | NOT NULL | Lista de nombres de variables |
| metrics | JSONB | NULL | Métricas publicadas por ML (`test_metrics` de `metadata.json`) |
| threshold | NUMERIC(4,3) | NOT NULL, CHECK 0..1 | Umbral de probabilidad con el que la versión recomienda regar (`metadata.threshold`) |
| is_active | BOOLEAN | NOT NULL, DEFAULT false | Modelo vigente |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Registro |


**Índices:** UNIQUE(name,version); UNIQUE INDEX(name) WHERE is_active, para que haya un solo modelo activo por tarea (`name`, hoy `irrigation`).

**Notas:** features debe ser arreglo JSON de cadenas, en el orden en que el modelo las recibe; metrics objeto JSON; los dos los valida el servicio. `threshold` va con la versión y no en configuración porque ML lo elige al exportar y cambia con cada entrenamiento (`docs/ml/modelos.md` §7; `irrigation-0.2.0` usa 0,21). Activar una versión desactiva la anterior de la misma tarea en la misma transacción. El comando `avonitor-register-model ruta/metadata.json` registra un modelo exportado por `ml/` (`model_version` → `version`, `candidate` → `algorithm`, `test_metrics` → `metrics`) y lo deja vigente. targets y próxima ejecución se presentan desde configuración/programador, no son obligatoriamente columnas del modelo.

#### `recommendations`

Ejecuciones de análisis y recomendación binaria. **Propietario:** `irrigation`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| node_id | UUID | NOT NULL, FK → nodes.id | Nodo analizado |
| model_id | UUID | NULL, FK → ai_models.id | Versión exacta; NULL si el core no pudo consultar el modelo |
| irrigation_recommended | BOOLEAN | NOT NULL | Salida binaria (probabilidad ≥ `ai_models.threshold`, salvo veto del core) |
| probability | NUMERIC(5,4) | NULL, CHECK 0..1 | Probabilidad que dio el modelo; NULL si no hubo modelo |
| inputs | JSONB | NOT NULL | Vector completo de features que vio el modelo, por nombre (`ai_models.features`) |
| trigger | VARCHAR(12) | NOT NULL, CHECK manual/automatic | Origen de ejecución |
| reason | TEXT | NULL | Explicación de core |
| quality | JSONB | NULL | Revisión de calidad de la lectura con la misma serie (ADR 0013): `{model_version, findings[]}`; NULL si la inferencia no respondió o es anterior al detector. Con una falla de la sonda del suelo el riego automático no arranca |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Momento de análisis |


**Índices:** INDEX(node_id,created_at DESC); INDEX(model_id,created_at DESC); UNIQUE(id,node_id) para la FK compuesta desde irrigation_commands.

**Notas:** No hay confidence, risk_level ni duración sugerida. La finca se obtiene a través de nodes.farm_id; evita redundancia. inputs guarda instantánea histórica de las entradas: desde `irrigation-0.2.0` el modelo usa 38 features (las seis del FDC más las de ventana), no solo seis, y guardarlas todas permite auditar y reentrenar con lo que vio; una feature sin dato va como `null`.

**Sin modelo no se riega (tarjeta «Inferencia del modelo y recomendación de riego»):** si la inferencia no responde, no hay modelo activo o faltan los datos, se guarda la recomendación igual, con `model_id` y `probability` en NULL, `irrigation_recommended = false` y `reason` explicando por qué. Lo aseguran CHECK ((model_id IS NULL) = (probability IS NULL)) y CHECK (model_id IS NOT NULL OR (NOT irrigation_recommended AND reason IS NOT NULL)). Así la web muestra que el análisis falló en vez de no mostrar nada. El servicio, además, no registra un `start` automático sin una recomendación del mismo nodo que consultó el modelo y recomendó regar.

#### `irrigation_node_settings`

Configuración de riego por nodo. **Propietario:** `irrigation`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| node_id | UUID | PK, FK → nodes.id | Nodo |
| automatic_mode | BOOLEAN | NOT NULL, DEFAULT false | Permitir decisión automática |
| max_duration_s | INTEGER | NOT NULL, DEFAULT 3600, CHECK 60..3600 | Límite de seguridad de cualquier riego del nodo (RF-16, RF-20) |
| soil_moisture_trigger_pct | NUMERIC(5,2) | NOT NULL, DEFAULT 45.00, CHECK 5..95 | Humedad del suelo de disparo del riego automático (RF-20); 45 % es el valor provisional de `umbrales.md` §4 |
| read_interval_s | INTEGER | NOT NULL, DEFAULT 60, CHECK 10..3600 | Cada cuánto lee el nodo (RF-20); 60 s es RNF-11 |
| nominal_flow_lpm | NUMERIC(6,2) | NULL, CHECK > 0 AND <= 200 | Caudal nominal de la bomba en L/min (RF-14); NULL = no se estiman litros |
| updated_by | UUID | NULL, FK → users.id ON DELETE RESTRICT | Quién hizo el último ajuste; NULL si es el valor inicial |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Último ajuste |


**Índices:** PK(node_id); INDEX(updated_by).

**Notas:** La API no emite un `start` con `duration_s > max_duration_s`, sea manual o automático; el firmware corta por `duration_s` siempre. `max_duration_s` no baja de 60 porque el riego manual empieza en 60 s (DEC-003). Los parámetros de RF-20 (`max_duration_s`, `soil_moisture_trigger_pct`, `read_interval_s`, `nominal_flow_lpm`) los cambia solo el rol `admin` desde la web (`PATCH /irrigation/nodes/{node_id}/settings`); `automatic_mode` lo cambia también el `farmer` (RF-15). Son parámetros, no secretos: aquí no se guardan credenciales del nodo ni del broker. Los rangos se repiten en el servicio del core para responder `422` con un mensaje claro antes de llegar al `CHECK`. [POR CONFIRMAR] `read_interval_s` todavía no llega al nodo: hace falta un mensaje de configuración en `contracts/` (no existe); mientras tanto el nodo usa su valor por defecto y el core usa este para calcular pérdida de lecturas. Igual con `soil_moisture_trigger_pct` frente a la histéresis del firmware (`umbrales.md` §2.1.1).

#### `irrigation_commands`

Comandos emitidos y datos de agua aplicada. **Propietario:** `irrigation`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| command_id | UUID | PK | ID de contrato MQTT |
| node_id | UUID | NOT NULL, FK → nodes.id | Nodo |
| recommendation_id | UUID | NULL | Recomendación del mismo nodo: FK compuesta (recommendation_id,node_id) → recommendations(id,node_id) |
| requested_by | UUID | NULL, FK → users.id ON DELETE RESTRICT | Autor humano; NULL si automático |
| action | VARCHAR(10) | NOT NULL, CHECK start/stop | Acción |
| duration_s | INTEGER | NULL; con start, CHECK 60..3600 si origin = manual y 1..3600 si no | Máximo de riego |
| origin | VARCHAR(12) | NOT NULL, CHECK manual/automatic/schedule | Origen MQTT |
| issued_at | TIMESTAMPTZ | NOT NULL | Orden emitida |
| sent_at | TIMESTAMPTZ | NULL, CHECK >= issued_at | Cuándo la tomó el ingestor para publicarla (ADR 0008); NULL mientras no se envía. Evita reenviarla en cada vuelta |
| finished_at | TIMESTAMPTZ | NULL, CHECK >= issued_at | Hora de fin real (RF-17); NULL mientras el riego sigue |
| end_reason | VARCHAR(20) | NULL, CHECK IN (completed, stopped_by_user, safety_timeout, invalid_readings, rain, node_offline, rejected, expired, failed) | Motivo de fin (RF-16, RF-17) |
| water_volume_l | NUMERIC(12,3) | NULL, CHECK >= 0 | Litros aplicados al cerrar ciclo |
| water_volume_source | VARCHAR(10) | NULL, CHECK measured/estimated/simulated | `measured` (caudalímetro), `estimated` (tiempo × `nominal_flow_lpm`) o `simulated` (simulador) |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Registro |


**Índices:** INDEX(node_id,issued_at DESC); INDEX(requested_by); INDEX(recommendation_id) WHERE recommendation_id IS NOT NULL; INDEX(issued_at) WHERE sent_at IS NULL (la cola del ingestor).

**Notas:** requested_by no se envía en MQTT v1; dato interno de API. CHECK ((origin = 'manual' AND requested_by IS NOT NULL) OR (origin IN ('automatic','schedule') AND requested_by IS NULL)); [POR CONFIRMAR] que `schedule` no tenga autor humano. ON DELETE RESTRICT y no SET NULL en `requested_by`, `irrigation_node_settings.updated_by`, `reports.created_by`, `manual_readings.recorded_by` y `hand_waterings.recorded_by`: SET NULL rompería el CHECK de un riego manual y borraría quién hizo qué. CHECK ((water_volume_l IS NULL) = (water_volume_source IS NULL)): el caudalímetro es opcional; sin él, el core estima los litros al cerrar el riego (`estimated`) si el nodo tiene `nominal_flow_lpm`, y si no los deja en NULL. Los del simulador son `simulated`. Solo un caudalímetro produce `measured`, y la web marca los demás.

**Fin del riego (RF-16, RF-17):** `finished_at` y `end_reason` solo existen en órdenes `start` y van juntos: CHECK (action = 'start' OR (finished_at IS NULL AND end_reason IS NULL)) y CHECK ((finished_at IS NULL) = (end_reason IS NULL)). El inicio real es el `received_at` del evento `accepted` y la duración real, `finished_at` menos ese instante. Motivos:

| `end_reason` | Cuándo |
|---|---|
| `completed` | El nodo cumplió `duration_s` y confirmó `completed` |
| `stopped_by_user` | Una persona mandó `stop` |
| `safety_timeout` | Corte por tiempo máximo (`max_duration_s` o 60 min) en el nodo o en el backend |
| `invalid_readings` | Lecturas inconsistentes o ausentes durante el riego (RF-21) |
| `rain` | Riego automático cortado porque la probabilidad de lluvia subió a ≥ 70 % (DEC-004); un riego automático que no arranca por lluvia no crea orden y su motivo queda en `recommendations.reason` |
| `node_offline` | El nodo perdió la conexión y cortó por su cuenta |
| `rejected` | El nodo rechazó la orden (ack `rejected`) |
| `expired` | No llegó el ack a tiempo: `ORDER_TIMEOUT` (2 min [PROVISIONAL]) sin enviar desde `issued_at` o sin ack desde `sent_at` (ADR 0008). Un `stop` no vence: no tiene motivo de fin |
| `failed` | Cualquier otro error del nodo o del backend; `irrigation_command_events.detail` dice cuál |

Los cortes de seguridad (`safety_timeout`, `invalid_readings`, `rain`, `node_offline`) crean además una alerta con `alerts.command_id`.

**Hora regada (features `irrigation_hours_24h` y `hours_since_irrigation`):** en `ml/` una hora está regada si en ella cayó agua de riego. El core lo deduce de las órdenes y sus acks (`IrrigationService.irrigation_by_hour`, criterio en `domains/irrigation/history.py`):

- Solo cuentan las órdenes `start` con un ack `accepted`: una pendiente, rechazada o vencida no abrió la válvula.
- El riego empieza con el primer `accepted` (no en `issued_at`: una orden encolada mientras el broker estaba caído sale más tarde).
- Termina en lo primero que ocurra: `finished_at`, el primer ack `completed` o `accepted + duration_s` (el nodo corta el relé al cumplirla aunque pierda la conexión). Una orden en curso cuenta hasta ahí.
- La hora UTC `[h, h + 1 h)` está regada si se cruza con algún riego; se devuelven también los segundos regados, sin contar dos veces dos órdenes que se solapan.
- Un riego a mano (`hand_waterings`) también cuenta: la hora de `watered_at` queda regada siempre; con `duration_min` suma sus segundos desde `watered_at` (unidos con los de las órdenes). Sin duración no se supone ninguna: la hora va regada con `irrigated_s` en 0 si no hubo otra orden. Así el detector de calidad no toma la subida del suelo por una falla de la sonda (`soil_jump`).

#### `irrigation_command_events`

Confirmaciones MQTT de órdenes. **Propietario:** `irrigation`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| command_id | UUID | NOT NULL, FK → irrigation_commands.command_id | Comando |
| status | VARCHAR(12) | NOT NULL, CHECK accepted/rejected/completed | Confirmación del nodo |
| detail | VARCHAR(200) | NULL | Detalle |
| received_at | TIMESTAMPTZ | NOT NULL | Recepción |


**Índices:** INDEX(command_id,received_at DESC).

**Notas:** pending es estado interno del core mientras no existe ack (el ingestor envía la orden y registra el ack, ADR 0008); no se envía en el esquema MQTT de confirmaciones.

#### `hand_waterings`

Riegos hechos a mano (manguera o regadera) cerca de un nodo, sin pasar por la válvula. Los anota una persona desde la web. **Propietario:** `irrigation`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | BIGINT GENERATED ALWAYS AS IDENTITY | PK | `id` de la API |
| farm_id | UUID | NOT NULL, FK → farms.id | Finca del riego |
| node_id | UUID | NOT NULL | Nodo cercano (su sonda es la que ve el agua): FK compuesta (node_id,farm_id) → nodes(id,farm_id) |
| watered_at | TIMESTAMPTZ | NOT NULL | Cuándo empezó el riego |
| duration_min | SMALLINT | NULL, CHECK 1..240 | Minutos regados, si se saben |
| water_l | NUMERIC(6,1) | NULL, CHECK > 0 y ≤ 1000 | Litros, si se saben |
| notes | VARCHAR(200) | NULL | Observaciones |
| recorded_by | UUID | NOT NULL, FK → users.id ON DELETE RESTRICT | Quien lo anotó; la API muestra su nombre como `created_by` |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Registro |


**Índices:** INDEX(node_id,watered_at); INDEX(farm_id,watered_at); INDEX(recorded_by).

**Notas:** Coincide con `GET/POST /irrigation/hand-waterings` y `DELETE /irrigation/hand-waterings/{id}` de `datos-api.md`. Que `watered_at` no sea futura lo valida el servicio (como `manual_readings.measured_at`). No es un `irrigation_commands` con `origin = 'manual'`: ese es el riego que la app pide a la válvula. Los rangos de `duration_min` y `water_l` son [PROVISIONAL] (más de 4 h o de 1000 L para una planta es casi seguro un error de digitación). Lo borra quien lo anotó o un `admin`. Cómo cuenta en la serie horaria está en «Hora regada» de `irrigation_commands`.

### Dominio `alerts`

#### `alert_rules`

Reglas con umbral para toda una finca o para uno de sus nodos (RF-12). **Propietario:** `alerts`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| farm_id | UUID | NOT NULL, FK → farms.id | Finca dueña de la regla |
| node_id | UUID | NULL | Nodo objetivo (NULL: toda la finca); FK compuesta (node_id,farm_id) → nodes(id,farm_id) |
| name | VARCHAR(100) | NOT NULL | Nombre |
| metric_key | VARCHAR(80) | NOT NULL, CHECK soil_moisture_pct/air_temperature_c/air_humidity_pct | Variable de `telemetry.v2` (`light_detected` solo dice sí o no) |
| operator | VARCHAR(4) | NOT NULL, CHECK IN (<,<=,>,>=) | Operador |
| threshold_value | NUMERIC(12,3) | NOT NULL | Umbral configurado |
| severity | VARCHAR(12) | NOT NULL, CHECK info/warning/critical | Severidad |
| is_active | BOOLEAN | NOT NULL, DEFAULT true | Habilitada |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Creación |


**Índices:** INDEX(farm_id,is_active); INDEX(node_id,is_active).

**Notas:** `farm_id` es obligatorio: así la FK compuesta revisa siempre que el nodo de una regla sea de esa finca (MATCH SIMPLE: con `node_id` NULL la regla vale para toda la finca). Una finca arranca con las reglas de `domains/alerts/defaults.py`, tomadas de `umbrales.md` y [PROVISIONAL] (`avonitor-alert-rules`); solo se crean las que faltan por variable y operador, así que no pisan un umbral ajustado.

#### `alerts`

Alertas visibles en la maqueta. **Propietario:** `alerts`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| farm_id | UUID | NOT NULL, FK → farms.id | Finca |
| node_id | UUID | NULL | Nodo de origen: FK compuesta (node_id,farm_id) → nodes(id,farm_id) |
| rule_id | UUID | NULL, FK → alert_rules.id | Regla que cruzó la lectura (`kind = threshold`) |
| command_id | UUID | NULL, FK → irrigation_commands.command_id | Riego que terminó mal, si aplica (RF-16) |
| kind | VARCHAR(30) | NOT NULL, CHECK node_offline/irrigation_failed/threshold/anomaly | Condición que la generó; con ella el core no repite una alerta. `anomaly` es un hallazgo del detector `quality` (ADR 0013) |
| title | VARCHAR(150) | NOT NULL | Título |
| description | TEXT | NULL | Detalle |
| severity | VARCHAR(12) | NOT NULL, CHECK info/warning/critical | Severidad |
| status | VARCHAR(12) | NOT NULL, DEFAULT new, CHECK new/seen/resolved | Estado |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Generación |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Modificación |
| resolved_at | TIMESTAMPTZ | NULL | Resolución |
| displayed_at | TIMESTAMPTZ | NULL | Primera vez que una web la mostró (P-10): V5 se mide contra `created_at` |
| check_key | VARCHAR(40) | NULL | Revisión del detector (`soil_stuck`, `light_never`…); solo en `anomaly` |
| model_version | VARCHAR(40) | NULL | Versión del detector que la encontró (`quality-0.1.0`); solo en `anomaly` |
| evidence | JSONB | NULL | Números en que se basa (`{"hours": 8, "soil_moisture_pct": 43.2}`); solo en `anomaly` |
| feedback | BOOLEAN | NULL | Respuesta a «¿Fue correcta?»: la etiqueta real para medir y entrenar el detector |
| feedback_at | TIMESTAMPTZ | NULL | Cuándo se respondió; CHECK: con `feedback` y solo con él |
| feedback_by | UUID | NULL, FK → users.id ON DELETE RESTRICT | Quién respondió; con una respuesta el usuario se desactiva en vez de borrarse |


**Índices:** INDEX(farm_id,status,created_at DESC); INDEX(node_id,created_at DESC); UNIQUE(command_id) WHERE command_id IS NOT NULL (una alerta por orden); UNIQUE(node_id) WHERE kind = 'node_offline' AND status <> 'resolved' (una desconexión abierta por nodo); INDEX(rule_id); UNIQUE(rule_id,node_id) WHERE kind = 'threshold' AND status <> 'resolved' (una alerta abierta por regla y nodo); UNIQUE(node_id,check_key) WHERE kind = 'anomaly' AND status <> 'resolved' (una alerta abierta por falla y nodo).

**Notas:** Transiciones permitidas new→seen→resolved o new→resolved; controlar con servicio/transacción. `resolved_at` tiene valor solo si `status = resolved` (CHECK). `irrigation_failed` exige `command_id`, `node_offline` exige `node_id`, `threshold` exige `rule_id` y `node_id`, y `anomaly` exige `node_id`, `check_key` y `model_version`. Una `anomaly` se avisa una vez por episodio: resolverla con la falla presente no la repite; vuelve solo si entretanto una revisión no la encontró. Node_id puede ser NULL para alertas generales de finca. Un nodo que se reconecta no resuelve su alerta: la resuelve una persona, y mientras siga abierta una nueva caída no la repite. `node_offline` cubre también al nodo conectado que lleva más de 10 min sin datos (RF-21). El core avisa una vez por caída: solo crea otra si el nodo se desconectó después de su última alerta, así que resolverla mientras sigue caído no la vuelve a crear.

### Dominio `reports`

#### `reports`

Solicitudes y resultados de reportes del dashboard. **Propietario:** `reports`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| created_by | UUID | NOT NULL, FK → users.id ON DELETE RESTRICT | Autor |
| title | VARCHAR(150) | NOT NULL | Título |
| from_at | TIMESTAMPTZ | NOT NULL | Inicio de intervalo |
| to_at | TIMESTAMPTZ | NOT NULL, CHECK > from_at | Fin de intervalo |
| status | VARCHAR(12) | NOT NULL, CHECK generating/ready/failed | Estado; `failed` si la generación falla ([POR CONFIRMAR] `datos-api.md` solo lista `ready` y `generating`) |
| summary | JSONB | NULL | Resumen generado por core |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Creación |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Actualización |


**Índices:** INDEX(created_by,created_at DESC); INDEX(status,created_at DESC).

**Notas:** GET /reports lista reportes; intervalo no superior a 90 días según datos-api.md.

#### `report_nodes`

Conjunto de nodos incluidos en un reporte. **Propietario:** `reports`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| report_id | UUID | PK compuesta, FK → reports.id | Reporte |
| node_id | UUID | PK compuesta, FK → nodes.id | Nodo |


**Índices:** PK(report_id,node_id); INDEX(node_id,report_id).

**Notas:** Se evita guardar una lista mutable de UUID dentro de un campo de texto.

### Dominio `water`

Bombas de riego y la fuente de la que sacan el agua. Los litros no se guardan aquí: salen de
`irrigation_commands.water_volume_l` de los nodos de cada bomba (`WaterService`).

#### `pumps`

Una bomba de la finca y su fuente. **Propietario:** `water`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| farm_id | UUID | NOT NULL, FK → farms.id | Finca |
| name | VARCHAR(80) | NOT NULL, UNIQUE con farm_id | Nombre («Pozo del lote 1») |
| source_kind | VARCHAR(10) | NOT NULL, CHECK well/tank/network | Pozo, tanque o red |
| source_capacity_l | NUMERIC(12,1) | NULL; NULL si `network` | Volumen útil de la fuente |
| max_flow_lpm | NUMERIC(7,2) | NULL | Caudal de placa de la bomba |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Alta; desde aquí cuenta el total de litros |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Actualización |

#### `pump_nodes`

Qué bomba riega cada nodo. **Propietario:** `water`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| node_id | UUID | PK, FK → nodes.id | Nodo; a lo sumo una bomba |
| pump_id | UUID | NOT NULL, FK → pumps.id ON DELETE CASCADE | Bomba |

**Índices:** INDEX(pump_id).

#### `water_level_readings`

Mediciones a mano del agua que hay en la fuente. **Propietario:** `water`.

| Columna | Tipo PostgreSQL | Clave / restricción | Finalidad |
|---|---|---|---|
| id | UUID | PK | Identificador |
| pump_id | UUID | NOT NULL, FK → pumps.id ON DELETE CASCADE | Bomba |
| level_l | NUMERIC(12,1) | NOT NULL, CHECK ≥ 0 | Litros medidos |
| measured_at | TIMESTAMPTZ | NOT NULL | Cuándo se midió |
| recorded_by | UUID | NULL, FK → users.id ON DELETE SET NULL | Quién la registró |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Registro |

**Índices:** INDEX(pump_id, measured_at).

**Notas:** agua disponible = última medición − litros regados por los nodos de la bomba desde
entonces, nunca menos de cero. No cuenta la recarga del pozo: es una estimación hasta que haya
sensor de nivel o caudalímetro [PROVISIONAL].

## 6. Trazabilidad de contratos MQTT y endpoints

| Fuente | Campo / semántica | Destino del modelo |
|---|---|---|
| Tópico `avonitor/v1/{farm}/{node}/telemetry` | farm/node y mensaje | `farms.mqtt_farm_id`, `nodes.mqtt_node_id`, `telemetry_readings.node_id` |
| `telemetry.v2` | `schema`, `node_id`, `ts`, `seq` | `schema_version`, vínculo `nodes`, `observed_at`, `seq` |
| `telemetry.v2` | `readings` (`soil_moisture_pct`, `soil_adc_raw`, `air_temperature_c`, `air_humidity_pct`, `light_detected`), `sensors`, `battery_v`, `rssi_dbm` | Columnas numéricas, `light_detected BOOLEAN`, `sensors JSONB`, `battery_v`, `rssi_dbm` |
| `node-status.v1` + LWT | `online`, `firmware_version`, `uptime_s`, `valve_open`, `ts` opcional | `node_status`; `received_at` servidor |
| `irrigation-command.v1` | `command_id`, `action`, `duration_s`, `origin`, `issued_at` | `irrigation_commands`; `issued_at NOT NULL` es política de API |
| ACK MQTT | `status`, `detail` | `irrigation_command_events`; estados accepted/rejected/completed |
| `datos-api.md`: análisis | `irrigation_recommended`, `inputs`, `trigger`, `reason`, `model_version` | `recommendations` (+ `probability`) + FK `ai_models` (NULL si no hubo modelo) |
| Mensaje MQTT descartado | tópico, `ts`, error de validación | `rejected_readings` (RF-21) |
| `datos-api.md`: estado riego | `automatic_mode`, `max_duration_s`, `requested_by`, `water_volume_l`, `water_volume_source`, `finished_at`, `end_reason` | `irrigation_node_settings`, `irrigation_commands` (RF-14, RF-17) |
| `datos-api.md`: ajustes de riego | `soil_moisture_trigger_pct`, `read_interval_s`, `nominal_flow_lpm`, `max_duration_s` | `irrigation_node_settings` (RF-20, solo `admin`) |
| `datos-api.md`: sensores | `ok/no_data/offline/planned` | `sensor_status` |
| `datos-api.md`: servicio climático | `checks`, `provider`, `status`, `latency_ms` | `weather_service_checks`; agregados calculados |
| `datos-api.md`: reportes | `title`, `from/to`, `node_ids`, `created_by`, `status`, `summary` | `reports`, `report_nodes` |
| `datos-api.md`: pH | `/telemetry/manual-readings`: `node_id`, `variable` (`soil_ph`), `value`, `measured_at`, `notes`, `created_by` | `manual_readings` (`created_by` sale de `recorded_by` → `users.name`) |
| `datos-api.md`: riego a mano | `/irrigation/hand-waterings`: `node_id`, `watered_at`, `duration_min`, `water_l`, `notes`, `created_by`, `is_mine` | `hand_waterings` (`created_by` sale de `recorded_by` → `users.name`) |


**Aclaración de identificación:** `GET /farms` muestra `id` como `finca-uts` y `GET /devices` muestra `node_id` como `nodo-01`. La capa de servicios mapea estos identificadores públicos a UUID internos; no debe exponer UUID en su lugar sin actualizar la API.

## 7. Inteligencia artificial y variables de entrada

La tarea de `ml/configs/irrigation.yaml` es **clasificación binaria** (`irrigation_recommended BOOLEAN`). No almacenar `confidence` ni `risk_level`; tampoco suponer una duración sugerida del riego.

**Features contractuales:** `soil_moisture_pct`, `air_temperature_c`, `air_humidity_pct`, `light_detected` (0/1), `precipitation_mm`, `precipitation_probability_pct`. `recommendations.inputs JSONB` conserva la instantánea exacta usada en cada ejecución: todas las features de la versión (`ai_models.features`), no solo estas seis. `ai_models.features` guarda el listado asociado a la versión entrenada y `metrics` sus métricas publicadas por ML.

**Luz como feature:** `light_detected` solo distingue día y noche (umbral del potenciómetro del módulo LDR); entra al modelo como 0/1 y no se debe convertir ni aproximar a lux.

## 8. Luminosidad: representación segura

- El módulo LDR solo se conecta por su salida digital DO (GPIO16, `LOW` = iluminado, umbral fijado con el potenciómetro del módulo). `telemetry.v2` la publica como `light_detected` y se guarda en `telemetry_readings.light_detected BOOLEAN`. No hay lux ni ADC de la luz.

- `soil_adc_raw SMALLINT CHECK BETWEEN 0 AND 4095` (YL-100, GPIO34, ADC1 de 12 bits) llega en `telemetry.v2` junto a `soil_moisture_pct`.

## 9. Históricos, índices y rendimiento

Un mensaje/minuto/nodo = **1.440 filas/día**, **43.200 filas/30 días** y **525.600 filas/365 días**. Para 10 nodos: **5.256.000 filas/año**. Esto presupone una fila por paquete, no una fila por sensor y no incluye retransmisiones.

Índice principal: `CREATE INDEX idx_telemetry_node_date ON telemetry_readings (node_id, observed_at DESC);` — **solo como diseño**, todavía no ejecutar. Índices adicionales deben probarse con volumen y `EXPLAIN (ANALYZE, BUFFERS)`.

### 9.1. Últimas 20 lecturas

```sql
SELECT observed_at, soil_moisture_pct, air_temperature_c, air_humidity_pct, light_detected, soil_adc_raw
FROM telemetry_readings
WHERE node_id = $1
ORDER BY observed_at DESC LIMIT 20;
```

### 9.2. Históricos y agregación por hora UTC

```sql
SELECT date_trunc('hour', observed_at, 'UTC') AS hour_utc,
       round(avg(soil_moisture_pct), 2) AS avg_soil_pct,
       min(soil_moisture_pct) AS min_soil_pct,
       max(soil_moisture_pct) AS max_soil_pct
FROM telemetry_readings
WHERE node_id = $1 AND observed_at >= $2::timestamptz AND observed_at < $3::timestamptz
GROUP BY 1 ORDER BY 1;
```

### 9.3. Agregación por día UTC

```sql
SELECT date_trunc('day', observed_at, 'UTC') AS day_utc,
       round(avg(air_temperature_c), 2) AS avg_temp_c,
       min(air_temperature_c) AS min_temp_c, max(air_temperature_c) AS max_temp_c
FROM telemetry_readings
WHERE node_id = $1 AND observed_at >= $2::timestamptz AND observed_at < $3::timestamptz
GROUP BY 1 ORDER BY 1;
```

### 9.4. Fecha y rendimiento de la web

Las consultas de `/telemetry/history` limitan el período a 90 días y seleccionan intervalo 5m (hasta 6 h), 1h (hasta 7 días) o 1d (superior) (`domains/telemetry/history.py`). La API limitará `/telemetry/recent` a 1..720 filas y ordenará por `observed_at`, como indica `datos-api.md`. El simulador envía a 5 segundos, mientras el firmware objetivo lee a 60 segundos; evitar asumir la misma frecuencia de todas las fuentes.

### 9.5. Duplicados MQTT QoS 1

`seq` puede reiniciarse a cero con cada arranque y es opcional. Por tanto **no crear UNIQUE(node_id,seq)**. Para idempotencia se propone un identificador de evento persistente o huella de payload canónico por `(node_id, observed_at, hash_payload)` durante una ventana; esta propuesta requiere coordinación y no debe tratarse como regla contractual existente. `UNIQUE(node_id,observed_at)` tampoco es seguro sin verificar si un nodo emite más de un paquete con el mismo `ts`.

**Decisión (2026-11-18, PR de `feature/core-telemetry`):** un reenvío de QoS 1 repite el mensaje completo, con el mismo `ts` y el mismo `seq`. Por eso un mensaje es duplicado si coincide en `(node_id, observed_at, seq)`, y un `seq` ausente cuenta como igual a otro ausente.
- **Por qué alcanza:** dos lecturas reales del mismo nodo no comparten `ts` y `seq`. Tras un reinicio, `seq` vuelve a cero, pero el `ts` es otro.
- **Dónde se aplica:** `TelemetryService.record_reading` lo revisa antes de guardar y responde `duplicate=true` sin escribir. La base tiene `UNIQUE (node_id, observed_at, seq) NULLS NOT DISTINCT` (PostgreSQL 15+) como segunda barrera.
- **Índice:** el de esa restricción empieza por `(node_id, observed_at)` y sirve también a las últimas lecturas y al histórico, así que no se crea `idx_telemetry_node_date` aparte.

### 9.6. Retención y particiones

Conservar las lecturas completas durante el piloto; calcular agregados con SQL. Evaluar vistas materializadas/particionamiento solo cuando el volumen y los tiempos lo justifiquen. Si se particiona por tiempo, revisar las restricciones de clave única de PostgreSQL para tablas particionadas.

## 10. Reglas de integridad cruzadas

- Verificar que `nodes.plot_id` pertenezca a `nodes.farm_id` mediante FK compuesta `(plot_id,farm_id) → plots(id,farm_id)` y restricción `UNIQUE (id,farm_id)` en `plots`.

- `irrigation_commands.recommendation_id`, si existe, refiere una recomendación del mismo nodo: FK compuesta `(recommendation_id,node_id) → recommendations(id,node_id)` sobre `UNIQUE (id,node_id)`.

- `alerts`, `alert_rules`, `manual_readings` y `hand_waterings` ligan su nodo a su finca con FK compuesta `(node_id,farm_id) → nodes(id,farm_id)` sobre `UNIQUE (id,farm_id)` en `nodes`.

- `alerts.node_id`, `alert_rules.node_id` y `report_nodes.node_id` deben tener acceso coherente con la finca/usuario solicitante; la autorización corresponde al servicio de cada dominio.

- Riego `start` requiere `duration_s` dentro de 60..3600 si es manual (DEC-003) y de 1..3600 si es automático o programado (lo que admite el contrato), y en los dos casos sin superar `irrigation_node_settings.max_duration_s` (lo valida el servicio, porque un `CHECK` no compara con otra tabla). El nodo corta al finalizar `duration_s`, aunque falle la comunicación.

- `water_volume_l` se mantiene nullable y siempre va con `water_volume_source`; sin caudalímetro los litros son `estimated` o `simulated`, nunca `measured`.

- `weather_records` usa `forecast_issued_at` y `forecast_horizon_h` para distinguir pronósticos emitidos de observaciones. `GET /weather/today` puede agregar por finca y día.

## 11. Dependencias propuestas para `dominios.md`

```text
auth        → farms
devices     → farms, telemetry
telemetry   → (ninguno)
weather     → farms
irrigation  → telemetry, weather, devices, auth
alerts      → telemetry, irrigation, devices, farms
reports     → telemetry, irrigation, alerts, devices, farms, auth
water       → irrigation, devices
```

`pests` y `diseases` permanecen fuera de alcance. Las flechas describen **consumo de servicios**; no permiten importar `models` o `repository` de otro dominio. El ciclo `devices ↔ telemetry` se resuelve como en `dominios.md`: `telemetry` recibe el UUID del nodo ya resuelto y `devices` le pide las métricas derivadas.

## 12. Decisiones pendientes para aprobación técnica

| Punto | Decisión para coordinación |
|---|---|
| Duplicados QoS 1 | **Decidido** (2026-11-18): duplicado = mismo `(node_id, observed_at, seq)`, con `seq` nulo igual a nulo. Ver §9.5 |
| Usuarios invitados | **Hash decidido** (2026-11-18): scrypt de la biblioteca estándar (N=2^14, r=8, p=5, de OWASP), con los parámetros dentro del hash. Se adopta `CHECK (status <> 'active' OR password_hash IS NOT NULL)` porque no hay autenticación externa. **Activación decidida** (2026-11-19, P-27): el administrador crea al usuario `invited` con una contraseña temporal que le entrega en persona (no hay correo de invitación), y la persona la cambia en su primer inicio de sesión; al cambiarla pasa a `active` |
| Borrado de usuarios | **Decidido** (2026-11-19, P-27): `DELETE /users/{id}` borra al usuario si nada lo cita. Si tiene historial (riegos, reportes o lecturas manuales, con ON DELETE RESTRICT), la FK impide el borrado y la cuenta pasa a `disabled`: conserva nombre y correo para atribuir ese historial, pierde la contraseña y el acceso a fincas. El único `admin` activo no se puede quitar |
| Rol técnico de mantenimiento | **[PROVISIONAL]** (2026-11-25): `technician` ve todas las fincas como un `admin` y no lleva `farm_users`. Puede dar de alta y editar nodos, su código de conexión y la prueba en vivo, el kit y la salud de los sensores, el levantamiento de la finca y el servicio climático. No gestiona usuarios, fincas, lotes, bombas, reglas de alerta ni los ajustes de riego de RF-20, y no cuenta para el mínimo de un `admin` activo. Lo pidieron las pruebas con usuarios y lo eligió el responsable del desarrollo; falta que la coordinación lo confirme. Lo que sí confirmó (2026-11-28): como ve todas las fincas, riega a mano y cambia el modo automático en cualquiera, para probar la válvula al instalar o reparar un nodo; la orden queda a su nombre (`services/api/tests/test_deps.py`). Bajar la migración falla si queda algún técnico: no se convierte a nadie a otro rol |
| Integridad interdominio | Ordenar las migraciones para que las FK compuestas interdominio se creen después de sus tablas destino |
| Datos climáticos | **Decidido** (2026-11-19, D6): `precipitation_mm` = lluvia observada en las 24 h anteriores a la consulta; `precipitation_probability_pct` = la mayor probabilidad por hora de las 12 h siguientes, del pronóstico emitido en esa consulta. El horizonte de 12 h es [PROVISIONAL]: es corto para que la lluvia de mañana no bloquee hoy el riego de un suelo seco, porque la recomendación se recalcula en cada lectura. Se revisa con datos del piloto |
| Reportes | Confirmar almacenamiento de JSONB summary y generación asincrónica en core |
| Parámetros del nodo | Mensaje de `contracts/` para llevar `read_interval_s` (y, si se decide, la humedad de disparo) al nodo |
| Lecturas descartadas | Confirmar la retención de 90 días de `rejected_readings` |
