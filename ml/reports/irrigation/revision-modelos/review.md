# Revisión de modelos de riego

## Candidatos (mismo protocolo de train.py)

| Candidato | Features | AUC (VC) | F1 (VC) | Umbral | F1 prueba [IC 95 %] | AUC prueba [IC 95 %] | AUC-PR | Brier | ECE | Falsos riegos /1000 | Riegos perdidos /1000 | Latencia p50 (ms) | Tamaño (KB) | Ajuste (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `gradient_boosting` | 38 | 0.902 | 0.592 | 0.21 | 0.539 [0.47-0.60] | 0.926 [0.89-0.97] | 0.658 | 0.072 | 0.068 | 100.4 | 24.7 | 2.36 | 1825 | 1.3 |
| `gradient_boosting_balanced` | 38 | 0.904 | 0.596 | 0.40 | 0.526 [0.46-0.59] | 0.925 [0.89-0.97] | 0.652 | 0.094 | 0.092 | 108.7 | 24.0 | 2.40 | 1825 | 7.3 |
| `gradient_boosting_small` | 38 | 0.902 | 0.588 | 0.30 | 0.525 [0.46-0.59] | 0.910 [0.86-0.96] | 0.605 | 0.072 | 0.062 | 104.8 | 25.7 | 0.71 | 230 | 0.2 |
| `decision_tree_depth4` | 38 | 0.819 | 0.520 | 0.20 | 0.303 [0.21-0.38] | 0.791 [0.70-0.89] | 0.337 | 0.093 | 0.107 | 236.5 | 38.0 | 0.26 | 5 | 0.4 |
| `decision_tree_grid` | 38 | 0.847 | 0.503 | 0.51 | 0.523 [0.43-0.57] | 0.842 [0.76-0.92] | 0.420 | 0.094 | 0.089 | 85.2 | 32.9 | 0.26 | 19 | 0.7 |
| `logistic_regression` | 38 | 0.896 | 0.565 | 0.31 | 0.505 [0.44-0.57] | 0.905 [0.86-0.95] | 0.571 | 0.068 | 0.037 | 97.1 | 32.0 | 0.61 | 5 | 0.6 |
| `mlp` | 38 | 0.868 | 0.505 | 0.09 | 0.562 [0.49-0.61] | 0.928 [0.90-0.95] | 0.636 | 0.084 | 0.080 | 98.0 | 21.3 | 0.58 | 156 | 12.5 |
| `mlp_sequence` | 158 | 0.889 | 0.519 | 0.06 | 0.452 [0.38-0.52] | 0.875 [0.83-0.93] | 0.463 | 0.128 | 0.127 | 164.4 | 21.2 | 0.76 | 927 | 12.7 |
| `gradient_boosting_sequence` | 182 | 0.910 | 0.606 | 0.22 | 0.506 [0.43-0.59] | 0.920 [0.88-0.97] | 0.631 | 0.084 | 0.082 | 120.0 | 24.0 | 2.94 | 2004 | 5.2 |

## Otros grupos de validación

| Grupo | Grupos | F1 | AUC-ROC | AUC-PR |
|---|---|---|---|---|
| site_id | 56 | 0.576 | 0.905 | 0.581 |
| location | 14 | 0.595 | 0.902 | 0.621 |
| year | 11 | 0.638 | 0.932 | 0.671 |

## Umbral de `gradient_boosting` en las fincas de prueba

| Umbral | Precisión | Sensibilidad | F1 | Falsos riegos /1000 | Riegos perdidos /1000 |
|---|---|---|---|---|---|
| 0.21 | 0.421 | 0.748 | 0.539 | 100.4 | 24.7 |
| 0.3 | 0.453 | 0.723 | 0.557 | 85.2 | 27.1 |
| 0.4 | 0.487 | 0.705 | 0.576 | 72.7 | 28.8 |
| 0.5 | 0.517 | 0.682 | 0.589 | 62.2 | 31.0 |
| 0.6 | 0.548 | 0.658 | 0.598 | 53.0 | 33.4 |

## Por finca de prueba (`gradient_boosting`)

| Finca | Positivos | AUC-ROC | F1 |
|---|---|---|---|
| finca-000 | 0.0% | — | 0.000 |
| finca-005 | 13.3% | 0.901 | 0.529 |
| finca-012 | 14.7% | 0.943 | 0.248 |
| finca-013 | 11.5% | 0.964 | 0.479 |
| finca-033 | 18.0% | 0.970 | 0.524 |
| finca-036 | 4.7% | 0.992 | 0.578 |
| finca-045 | 11.6% | 0.919 | 0.580 |
| finca-046 | 0.0% | — | 0.000 |
| finca-048 | 0.0% | — | 0.000 |
| finca-050 | 0.0% | — | 0.000 |
| finca-054 | 27.3% | 0.865 | 0.554 |
| finca-057 | 16.0% | 0.963 | 0.736 |

## Etiqueta

| Medida | Valor |
|---|---|
| positives | 2364 |
| already_stressed_share | 0.9 |
| recall_already_stressed | 0.769 |
| recall_stress_within_24h | 0.557 |
| roc_auc_forecast_only | 0.877 |
| roc_auc_true_depletion | 1.0 |

## Árbol de profundidad 4

```
|--- soil_moisture_max_24h_pct <= 19.9
|   |--- irrigation_hours_24h <= 3.5
|   |   |--- air_temperature_max_24h_c <= 25.1
|   |   |   |--- soil_moisture_relative_30d <= 0.1
|   |   |   |   |--- class: 1
|   |   |   |--- soil_moisture_relative_30d >  0.1
|   |   |   |   |--- class: 0
|   |   |--- air_temperature_max_24h_c >  25.1
|   |   |   |--- climatic_balance_72h_mm <= 15.1
|   |   |   |   |--- class: 1
|   |   |   |--- climatic_balance_72h_mm >  15.1
|   |   |   |   |--- class: 0
|   |--- irrigation_hours_24h >  3.5
|   |   |--- soil_moisture_max_24h_pct <= 7.4
|   |   |   |--- class: 0
|   |   |--- soil_moisture_max_24h_pct >  7.4
|   |   |   |--- climatic_balance_72h_mm <= -3.2
|   |   |   |   |--- class: 0
|   |   |   |--- climatic_balance_72h_mm >  -3.2
|   |   |   |   |--- class: 0
|--- soil_moisture_max_24h_pct >  19.9
|   |--- irrigation_hours_24h <= 3.5
|   |   |--- hours_since_rain <= 254.5
|   |   |   |--- soil_moisture_max_24h_pct <= 37.2
|   |   |   |   |--- class: 0
|   |   |   |--- soil_moisture_max_24h_pct >  37.2
|   |   |   |   |--- class: 0
|   |   |--- hours_since_rain >  254.5
|   |   |   |--- hours_since_rain <= 423.5
|   |   |   |   |--- class: 0
|   |   |   |--- hours_since_rain >  423.5
|   |   |   |   |--- class: 1
|   |--- irrigation_hours_24h >  3.5
|   |   |--- soil_moisture_p05_30d_pct <= 33.3
|   |   |   |--- soil_moisture_p95_30d_pct <= 39.2
|   |   |   |   |--- class: 0
|   |   |   |--- soil_moisture_p95_30d_pct >  39.2
|   |   |   |   |--- class: 0
|   |   |--- soil_moisture_p05_30d_pct >  33.3
|   |   |   |--- precipitation_72h_mm <= 0.5
|   |   |   |   |--- class: 0
|   |   |   |--- precipitation_72h_mm >  0.5
|   |   |   |   |--- class: 0

```
