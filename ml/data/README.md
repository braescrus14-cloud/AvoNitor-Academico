# Datos

Los datos no se versionan en git. Se comparten en la sección **Archivos** del proyecto en
el CIAI Hub (o la carpeta de Drive del equipo), respetando esta misma estructura.
Documenta aquí cada dataset: origen, fecha, columnas y quién lo generó.

| Dataset | Origen | Columnas | Generado por |
|---|---|---|---|
| `raw/irrigation/node-readings/<node_id>/` | Real: nodo ESP32 en modo recolección (env `collector`) conectado por USB, una lectura cada 5 s (`interval_s` de la sesión en `manifest.json`) | `readings-*.csv` (hora UTC del PC, sesión, `seq`, las lecturas de `telemetry.v2`; vacío = sensor fallido), `events.csv` (riegos y notas), `manifest.json` (lugar, variedad, calibración) | `serial_collector record`; cómo en [`firmware/sensor-node/README.md`](../../firmware/sensor-node/README.md#recolectar-datos-para-el-modelo-modo-recolección) |
| `processed/irrigation/simulated-v2.csv.gz` | Simulado, 2026-11-18: `python -m avonitor_ml.tasks.irrigation.simulated_dataset`, semilla 42, 120.000 decisiones de 60 fincas con clima real 2015-2025, 10,7 % de clase 1 | Las features de `features` y `temporal_features`, `irrigation_recommended`, las líneas base `rule_v1` y `firmware_v15` y columnas de revisión (finca, suelo, manejo, ENSO, fallas…; no son features) | Se regenera igual con el comando; detalle en [`docs/ml/simulacion.md`](../../docs/ml/simulacion.md) |
| `external/climate/` | Open-Meteo (ERA5, CC BY 4.0), NASA POWER y ONI de NOAA, 14 municipios de Santander, 2015-2025 | Clima horario, lluvia mensual de referencia, ONI mensual; `manifest.json` con origen y fecha | `python -m avonitor_ml.tasks.irrigation.climate_sources` |
| `processed/irrigation/synthetic-v1.csv` | Sintético, 2026-11-18: `python -m avonitor_ml.tasks.irrigation.dataset`, semilla 42, 100.000 filas de Hass, Lorena y Criollo, 41 % de clase 1 | Las seis `features` de `configs/irrigation.yaml`, `irrigation_recommended`, y `label_rule` y `variety` (solo para revisar; no son features) | Se regenera igual con el comando; detalle en [`docs/ml/etiquetado.md`](../../docs/ml/etiquetado.md) |
