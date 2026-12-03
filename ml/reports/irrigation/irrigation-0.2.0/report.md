# Informe del modelo de riego irrigation-0.2.0

Generado por `python -m avonitor_ml.tasks.irrigation.train`. Explicación de la metodología en [`docs/ml/modelos.md`](../../../../docs/ml/modelos.md).

- Dataset: 120000 decisiones de 60 fincas, 10.7% con riego necesario.
- Prueba: 12 fincas que el modelo no vio al entrenar.
- Modelo elegido (mejor AUC en validación cruzada entre los desplegables): `gradient_boosting/temporal`.

## Comparación en las fincas de prueba

| Predictor | Features | AUC (VC) | F1 (VC) | Umbral | Exactitud | Precisión | Sensibilidad | F1 | AUC-ROC | AUC-PR | Brier |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Línea base: `rule_v1` | — | — | — | — | 0.603 | 0.163 | 0.740 | 0.267 | — | — | — |
| Línea base: `firmware_v15` | — | — | — | — | 0.208 | 0.082 | 0.692 | 0.146 | — | — | — |
| `gradient_boosting/context` | 43 | 0.924 | 0.614 | 0.24 | 0.862 | 0.394 | 0.774 | 0.523 | 0.919 | 0.637 | 0.092 |
| **`gradient_boosting/temporal`** (elegido) | 38 | 0.918 | 0.591 | 0.21 | 0.877 | 0.426 | 0.745 | 0.542 | 0.926 | 0.658 | 0.071 |
| `logistic_regression/temporal` | 38 | 0.907 | 0.565 | 0.34 | 0.876 | 0.413 | 0.638 | 0.502 | 0.905 | 0.571 | 0.068 |
| `random_forest/context` | 43 | 0.905 | 0.560 | 0.32 | 0.865 | 0.400 | 0.760 | 0.524 | 0.912 | 0.582 | 0.069 |
| `logistic_regression/context` | 43 | 0.904 | 0.560 | 0.34 | 0.839 | 0.350 | 0.758 | 0.479 | 0.904 | 0.577 | 0.095 |
| `random_forest/temporal` | 38 | 0.902 | 0.539 | 0.32 | 0.880 | 0.430 | 0.686 | 0.528 | 0.913 | 0.585 | 0.062 |
| `decision_tree/context` | 43 | 0.869 | 0.528 | 0.15 | 0.799 | 0.303 | 0.813 | 0.442 | 0.847 | 0.395 | 0.103 |
| `decision_tree/temporal` | 38 | 0.863 | 0.503 | 0.51 | 0.882 | 0.432 | 0.663 | 0.523 | 0.842 | 0.420 | 0.094 |
| `logistic_regression/base` | 6 | 0.829 | 0.435 | 0.25 | 0.860 | 0.358 | 0.545 | 0.432 | 0.801 | 0.477 | 0.071 |
| `random_forest/base` | 6 | 0.817 | 0.420 | 0.21 | 0.837 | 0.316 | 0.580 | 0.409 | 0.796 | 0.437 | 0.072 |
| `gradient_boosting/base` | 6 | 0.811 | 0.402 | 0.26 | 0.816 | 0.283 | 0.580 | 0.380 | 0.786 | 0.370 | 0.086 |
| `decision_tree/base` | 6 | 0.781 | 0.415 | 0.28 | 0.846 | 0.312 | 0.482 | 0.379 | 0.784 | 0.352 | 0.083 |

## Árbol de Decisión frente a Random Forest (FDC)

| Conjunto | Árbol: F1 / exactitud | Random Forest: F1 / exactitud | ¿Cumple 0,80? |
|---|---|---|---|
| base | 0.379 / 0.846 | 0.409 / 0.837 | no (RF) |
| context | 0.442 / 0.799 | 0.524 / 0.865 | no (RF) |
| temporal | 0.523 / 0.882 | 0.528 / 0.880 | no (RF) |

## Matriz de confusión del modelo elegido

| | Predice no regar | Predice regar |
|---|---|---|
| **No hacía falta** | 19456 | 2372 |
| **Hacía falta** | 602 | 1762 |

## Por escenario

| Escenario | Filas | Positivos | F1 regla R1-R6 | F1 firmware | F1 modelo | Exactitud modelo |
|---|---|---|---|---|---|---|
| variety=booth_8 | 2009 | 0.13 | 0.668 | 0.203 | 0.566 | 0.911 |
| variety=choquette | 6022 | 0.08 | 0.208 | 0.147 | 0.515 | 0.871 |
| variety=criollo | 8046 | 0.15 | 0.358 | 0.188 | 0.554 | 0.833 |
| variety=hass | 4129 | 0.02 | 0.000 | 0.000 | 0.567 | 0.986 |
| variety=lorena | 3986 | 0.09 | 0.191 | 0.174 | 0.540 | 0.846 |
| soil_texture=andisol | 2032 | 0.05 | 0.000 | 0.000 | 0.567 | 0.972 |
| soil_texture=arcilloso | 6045 | 0.10 | 0.449 | 0.053 | 0.669 | 0.939 |
| soil_texture=franco | 12065 | 0.14 | 0.297 | 0.234 | 0.514 | 0.789 |
| soil_texture=franco_arenoso | 4050 | 0.00 | 0.000 | 0.000 | 0.000 | 1.000 |
| management=calendar | 6016 | 0.17 | 0.406 | 0.305 | 0.562 | 0.785 |
| management=firmware | 14130 | 0.05 | 0.148 | 0.025 | 0.545 | 0.960 |
| management=manual | 2013 | 0.12 | 0.219 | 0.220 | 0.481 | 0.753 |
| management=rainfed | 2033 | 0.18 | 0.319 | 0.304 | 0.540 | 0.698 |
| dht_type=dht11 | 9994 | 0.05 | 0.163 | 0.079 | 0.401 | 0.919 |
| dht_type=dht22 | 14198 | 0.13 | 0.346 | 0.196 | 0.580 | 0.848 |
| enso_phase=neutral | 9538 | 0.11 | 0.321 | 0.183 | 0.626 | 0.894 |
| enso_phase=nina | 9427 | 0.07 | 0.167 | 0.053 | 0.413 | 0.864 |
| enso_phase=nino | 5227 | 0.12 | 0.326 | 0.212 | 0.576 | 0.870 |
| near_water=False | 18100 | 0.11 | 0.314 | 0.188 | 0.524 | 0.849 |
| near_water=True | 6092 | 0.05 | 0.086 | 0.004 | 0.676 | 0.959 |
| drought=False | 17375 | 0.03 | 0.079 | 0.030 | 0.295 | 0.904 |
| drought=True | 6817 | 0.28 | 0.506 | 0.367 | 0.684 | 0.809 |
| heatwave=False | 23758 | 0.10 | 0.260 | 0.141 | 0.536 | 0.877 |
| heatwave=True | 434 | 0.20 | 0.649 | 0.358 | 0.746 | 0.887 |
| frost=False | 24182 | 0.10 | 0.267 | 0.146 | 0.542 | 0.877 |
| soil_stuck=False | 24058 | 0.10 | 0.267 | 0.145 | 0.541 | 0.877 |
| soil_stuck=True | 134 | 0.11 | 0.276 | 0.213 | 0.703 | 0.918 |
| soil_disconnected=False | 24138 | 0.10 | 0.266 | 0.145 | 0.542 | 0.877 |
| soil_disconnected=True | 54 | 0.26 | 0.453 | 0.412 | 0.750 | 0.889 |
| node_offline=False | 23902 | 0.10 | 0.268 | 0.145 | 0.543 | 0.877 |
| node_offline=True | 290 | 0.12 | 0.000 | 0.176 | 0.474 | 0.862 |
| pump_failure=False | 23684 | 0.10 | 0.271 | 0.148 | 0.549 | 0.878 |
| pump_failure=True | 508 | 0.03 | 0.009 | 0.014 | 0.090 | 0.841 |

## Features que más usa el modelo (caída del AUC al barajarlas)

| Feature | Importancia |
|---|---|
| `soil_moisture_p95_30d_pct` | 0.0434 |
| `irrigation_hours_24h` | 0.0372 |
| `season_sin` | 0.0225 |
| `hours_since_irrigation` | 0.0220 |
| `season_cos` | 0.0186 |
| `soil_moisture_p05_30d_pct` | 0.0184 |
| `soil_moisture_max_24h_pct` | 0.0175 |
| `climatic_balance_72h_mm` | 0.0132 |
| `soil_moisture_relative_30d` | 0.0100 |
| `soil_moisture_pct` | 0.0066 |
| `race_antillana_share` | 0.0061 |
| `air_temperature_max_24h_c` | 0.0057 |
| `soil_moisture_drop_from_max_7d_pct` | 0.0051 |
| `hours_since_rain` | 0.0042 |
| `air_temperature_min_24h_c` | 0.0025 |
