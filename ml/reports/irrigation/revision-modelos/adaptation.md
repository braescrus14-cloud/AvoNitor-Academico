# Adaptación al piloto simulado

Umbral del modelo de simulación: 0.21

## Dominio `calibration`

Fincas del piloto: ['finca-002', 'finca-005']; positivos: 11.4%. Techo (VC por finca en el dominio): AUC 0.813, F1 0.414.

Modelo de simulación sin ajustes en todas las fincas del dominio, con y sin las features relativas: AUC 0.929 / 0.914, F1 0.641 / 0.611.

| Días (filas / positivos) | Estrategia | Mismas fincas: AUC / F1 / falsos /1000 | Fincas nuevas: AUC / F1 / falsos /1000 |
|---|---|---|---|
| 7 (199 / 0) | `as_is` | 0.962 / 0.822 / 34.9 | 0.916 / 0.565 / 41.4 |
| 7 (199 / 0) | `threshold` | sin las dos clases | — |
| 7 (199 / 0) | `platt` | sin las dos clases | — |
| 7 (199 / 0) | `warm_start` | sin las dos clases | — |
| 7 (199 / 0) | `pilot_only` | sin las dos clases | — |
| 7 (199 / 0) | `mixed` | sin las dos clases | — |
| 30 (860 / 67) | `as_is` | 0.963 / 0.825 / 32.9 | 0.916 / 0.565 / 41.4 |
| 30 (860 / 67) | `threshold` | 0.963 / 0.771 / 10.8 | 0.916 / 0.539 / 17.5 |
| 30 (860 / 67) | `platt` | 0.963 / 0.769 / 10.7 | 0.916 / 0.537 / 17.3 |
| 30 (860 / 67) | `warm_start` | 0.971 / 0.797 / 16.3 | 0.879 / 0.398 / 14.0 |
| 30 (860 / 67) | `pilot_only` | 0.822 / 0.519 / 136.8 | 0.650 / 0.146 / 66.5 |
| 30 (860 / 67) | `mixed` | 0.967 / 0.650 / 4.1 | 0.915 / 0.477 / 8.3 |
| 90 (2518 / 894) | `as_is` | 0.963 / 0.811 / 28.6 | 0.916 / 0.565 / 41.4 |
| 90 (2518 / 894) | `threshold` | 0.963 / 0.815 / 33.4 | 0.916 / 0.563 / 46.3 |
| 90 (2518 / 894) | `platt` | 0.963 / 0.814 / 34.9 | 0.916 / 0.562 / 47.7 |
| 90 (2518 / 894) | `warm_start` | 0.971 / 0.821 / 86.1 | 0.862 / 0.320 / 41.9 |
| 90 (2518 / 894) | `pilot_only` | 0.877 / 0.651 / 285.8 | 0.627 / 0.202 / 124.0 |
| 90 (2518 / 894) | `mixed` | 0.968 / 0.786 / 16.2 | 0.913 / 0.545 / 23.0 |

## Dominio `moderate`

Fincas del piloto: ['finca-002', 'finca-005']; positivos: 20.0%. Techo (VC por finca en el dominio): AUC 0.792, F1 0.568.

Modelo de simulación sin ajustes en todas las fincas del dominio, con y sin las features relativas: AUC 0.911 / 0.879, F1 0.664 / 0.623.

| Días (filas / positivos) | Estrategia | Mismas fincas: AUC / F1 / falsos /1000 | Fincas nuevas: AUC / F1 / falsos /1000 |
|---|---|---|---|
| 7 (199 / 0) | `as_is` | 0.933 / 0.786 / 29.8 | 0.905 / 0.628 / 31.2 |
| 7 (199 / 0) | `threshold` | sin las dos clases | — |
| 7 (199 / 0) | `platt` | sin las dos clases | — |
| 7 (199 / 0) | `warm_start` | sin las dos clases | — |
| 7 (199 / 0) | `pilot_only` | sin las dos clases | — |
| 7 (199 / 0) | `mixed` | sin las dos clases | — |
| 30 (860 / 179) | `as_is` | 0.935 / 0.787 / 28.0 | 0.905 / 0.628 / 31.2 |
| 30 (860 / 179) | `threshold` | 0.935 / 0.756 / 19.1 | 0.905 / 0.603 / 20.8 |
| 30 (860 / 179) | `platt` | 0.935 / 0.781 / 25.9 | 0.905 / 0.624 / 28.6 |
| 30 (860 / 179) | `warm_start` | 0.954 / 0.839 / 81.5 | 0.871 / 0.566 / 56.2 |
| 30 (860 / 179) | `pilot_only` | 0.847 / 0.705 / 284.5 | 0.728 / 0.450 / 176.2 |
| 30 (860 / 179) | `mixed` | 0.940 / 0.812 / 87.1 | 0.902 / 0.632 / 84.4 |
| 90 (2518 / 1145) | `as_is` | 0.936 / 0.767 / 19.9 | 0.905 / 0.628 / 31.2 |
| 90 (2518 / 1145) | `threshold` | 0.936 / 0.753 / 16.4 | 0.905 / 0.619 / 26.7 |
| 90 (2518 / 1145) | `platt` | 0.936 / 0.753 / 16.8 | 0.905 / 0.619 / 27.0 |
| 90 (2518 / 1145) | `warm_start` | 0.938 / 0.777 / 54.9 | 0.880 / 0.532 / 39.9 |
| 90 (2518 / 1145) | `pilot_only` | 0.843 / 0.720 / 248.8 | 0.724 / 0.475 / 133.7 |
| 90 (2518 / 1145) | `mixed` | 0.942 / 0.751 / 20.2 | 0.903 / 0.597 / 21.6 |

## Dominio `strong`

Fincas del piloto: ['finca-002', 'finca-005']; positivos: 24.2%. Techo (VC por finca en el dominio): AUC 0.735, F1 0.558.

Modelo de simulación sin ajustes en todas las fincas del dominio, con y sin las features relativas: AUC 0.843 / 0.821, F1 0.620 / 0.592.

| Días (filas / positivos) | Estrategia | Mismas fincas: AUC / F1 / falsos /1000 | Fincas nuevas: AUC / F1 / falsos /1000 |
|---|---|---|---|
| 7 (199 / 0) | `as_is` | 0.914 / 0.756 / 208.8 | 0.829 / 0.582 / 119.5 |
| 7 (199 / 0) | `threshold` | sin las dos clases | — |
| 7 (199 / 0) | `platt` | sin las dos clases | — |
| 7 (199 / 0) | `warm_start` | sin las dos clases | — |
| 7 (199 / 0) | `pilot_only` | sin las dos clases | — |
| 7 (199 / 0) | `mixed` | sin las dos clases | — |
| 30 (860 / 236) | `as_is` | 0.925 / 0.766 / 202.9 | 0.829 / 0.582 / 119.5 |
| 30 (860 / 236) | `threshold` | 0.925 / 0.806 / 126.1 | 0.829 / 0.566 / 73.3 |
| 30 (860 / 236) | `platt` | 0.925 / 0.797 / 142.5 | 0.829 / 0.572 / 81.3 |
| 30 (860 / 236) | `warm_start` | 0.900 / 0.692 / 39.2 | 0.830 / 0.506 / 34.6 |
| 30 (860 / 236) | `pilot_only` | 0.647 / 0.226 / 48.6 | 0.729 / 0.273 / 39.9 |
| 30 (860 / 236) | `mixed` | 0.924 / 0.688 / 337.8 | 0.822 / 0.554 / 218.5 |
| 90 (2518 / 1313) | `as_is` | 0.924 / 0.753 / 200.1 | 0.829 / 0.582 / 119.5 |
| 90 (2518 / 1313) | `threshold` | 0.924 / 0.802 / 70.1 | 0.829 / 0.516 / 43.7 |
| 90 (2518 / 1313) | `platt` | 0.924 / 0.804 / 81.7 | 0.829 / 0.535 / 50.0 |
| 90 (2518 / 1313) | `warm_start` | 0.919 / 0.744 / 221.6 | 0.743 / 0.489 / 122.5 |
| 90 (2518 / 1313) | `pilot_only` | 0.827 / 0.726 / 242.1 | 0.696 / 0.400 / 158.6 |
| 90 (2518 / 1313) | `mixed` | 0.938 / 0.770 / 179.3 | 0.814 / 0.555 / 105.0 |
