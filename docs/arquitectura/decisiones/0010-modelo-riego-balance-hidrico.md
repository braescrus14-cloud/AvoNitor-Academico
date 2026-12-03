# 0010 · Modelo de riego con etiqueta de balance hídrico y features de ventana

**Estado:** propuesta · 2026-11-18 · amplía el modelo de riego de RF-11; no cambia `contracts/`

## Contexto
El modelo de riego (RF-11) se entrenaba con un dataset sintético cuya etiqueta sale de la regla
R1-R6 aplicada a las mismas seis lecturas que ve el modelo ([`docs/ml/etiquetado.md`](../../ml/etiquetado.md)).
Con eso:

- **El modelo solo copia la regla.** Un Árbol de Decisión de profundidad 5 encuentra sus
  umbrales (45 %, 70 %, 4,5 °C y 15 mm), así que el modelo no aporta nada que la regla no haga.
- **La comparación del FDC no dice nada.** El Árbol y el Random Forest empatan (97,8 %) en el
  techo del ruido.
- **No se mide lo que pasa en una finca real**, donde fallan las cosas que la regla no ve:
  - la misma lectura del YL-100 significa distinta agua en cada suelo;
  - las sondas se descalibran;
  - el pronóstico de Open-Meteo se equivoca y su lluvia está sesgada;
  - el freático, la pendiente y el manejo cambian cuánto dura el agua.

## Decisión
1. **Etiqueta física y contrafactual.** `irrigation_recommended = 1` si, sin regar, el agotamiento
   de la zona de raíces pasaría el agua fácilmente aprovechable (FAO-56) en las próximas 24 h,
   con el clima que de verdad ocurre. La salvaguarda de frío por variedad se mantiene (0 con
   helada).
2. **Dataset v2 de un simulador agrohidrológico.** Usa clima real de Santander: Open-Meteo/ERA5
   de 2015-2025 de 14 municipios, corregido con NASA POWER, y el ONI de NOAA. Simula fincas,
   suelos, freático, manejo, sensores con fallas y el error medido del pronóstico
   ([`docs/ml/simulacion.md`](../../ml/simulacion.md)). El dataset v1 y su regla se conservan como
   línea base.
3. **Features de ventana además de las seis del FDC** (`temporal_features` en
   `ml/configs/irrigation.yaml`). Se calculan en el core con lo que el sistema ya guarda
   (`telemetry_readings`, `weather_records`, `irrigation_commands`), **sin cambiar `contracts/`**,
   como ya proponía `umbrales.md` («Variables derivadas propuestas»). Incluyen:
   - autocalibración de la sonda (percentiles de 30 días);
   - balance climático y ET0 desde el último mojado;
   - historial de riego;
   - hora y estación;
   - rasgos raciales de la variedad.
4. **Variedad por rasgos, no por nombre.** Catálogo `varieties` (composición por raza y umbral de
   frío). Una variedad nueva no exige reentrenar; una desconocida se trata como la más sensible al
   frío.
5. **Comparación ampliada.** Se mantiene Árbol de Decisión frente a Random Forest (FDC) y se suman
   regresión logística y Gradient Boosting (`HistGradientBoostingClassifier` de scikit-learn, sin
   dependencias nuevas). La evaluación separa **fincas completas** y se elige por validación
   cruzada agrupada por finca. Resultados en [`docs/ml/modelos.md`](../../ml/modelos.md).

## Consecuencias
- **`services/inference`.** Pasa de 6 a 38 features. Lee `features` y `threshold` de
  `metadata.json` y devuelve la versión y la probabilidad. `IrrigationFeatures` deja de ser fijo.
- **Core.** Necesita un servicio que calcule las features de ventana con las mismas definiciones
  que `ml/` (`hourly_features.py`, con `serving.py` de referencia). También necesita clima con
  `past_days`, ET0 y la lluvia horaria pronosticada, y acceso de `irrigation` a `crops.variety`.
  `recommendations.inputs` guarda el vector completo y `ai_models`, el umbral.
- **Lo que no cambia.** El firmware, los contratos MQTT y las salvaguardas.
- **Reglas duras fuera del modelo.** La helada (R4), la lluvia ≥ 70 % en automático (DEC-004),
  los datos inválidos y el tope de duración se aplican en el core antes de crear la orden, sin
  importar lo que diga el modelo.
- **El historial de riego como feature crea un bucle.** Cuando el modelo riegue, cambiará la
  historia que ve. Hay que registrar quién decidió cada riego y revisar el modelo con datos
  reales ([`modelos.md`](../../ml/modelos.md), sección 6).
- **El FDC pide exactitud y F1 ≥ 0,80.** Con el YL-100 sin calibrar en campo, la exactitud
  cumple y el F1 no. Calibrar la sonda o cambiarla por una capacitiva es lo que más lo sube.
- **Alternativas descartadas:**
  - Seguir con la etiqueta de la regla: el modelo no aprende nada nuevo.
  - Un modelo secuencial (LSTM o GRU sobre la serie horaria): exige `torch` en producción y más
    datos; queda para cuando haya datos reales.
  - Agregar XGBoost o LightGBM: `HistGradientBoostingClassifier` es el mismo algoritmo, ya
    instalado.
