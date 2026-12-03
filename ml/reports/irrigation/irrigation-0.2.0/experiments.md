# Experimentos del modelo de riego

## Sensor de suelo

| Escenario | F1 | Exactitud | AUC-ROC | AUC-PR | Umbral | F1 regla R1-R6 |
|---|---|---|---|---|---|---|
| YL-100 como está (sin calibrar en campo) | 0.561 | 0.899 | 0.909 | 0.577 | 0.26 | 0.289 |
| YL-100 calibrado en campo y mantenido | 0.711 | 0.941 | 0.966 | 0.826 | 0.78 | 0.401 |
| Sensor capacitivo calibrado | 0.754 | 0.950 | 0.975 | 0.866 | 0.82 | 0.412 |

## Ablación de features

| Escenario | F1 | Exactitud | AUC-ROC | AUC-PR | Umbral | F1 regla R1-R6 |
|---|---|---|---|---|---|---|
| Completo | 0.561 | 0.899 | 0.909 | 0.577 | 0.26 | 0.289 |
| Sin historial de riego | 0.494 | 0.880 | 0.854 | 0.491 | 0.28 | 0.289 |
| Sin estación del año | 0.522 | 0.872 | 0.894 | 0.536 | 0.16 | 0.289 |
| Sin historial de riego ni estación | 0.477 | 0.883 | 0.832 | 0.454 | 0.35 | 0.289 |
