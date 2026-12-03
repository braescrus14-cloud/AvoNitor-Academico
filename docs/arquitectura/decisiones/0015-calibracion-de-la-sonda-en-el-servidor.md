# 0015 · Calibración de la sonda del suelo en el servidor, con ajuste automático

**Estado:** aceptada · 2026-11-25 (la coordinación eligió la opción «desde la web» y la aprobó) ·
no cambia `contracts/`: usa `soil_adc_raw` de `telemetry.v2`, que existe para esto

## Contexto

El nodo convierte el ADC del YL-100 en porcentaje con dos constantes del firmware:
`SOIL_ADC_DRY = 4095` y `SOIL_ADC_WET = 1639` (`firmware/sensor-node/include/defaults.h`,
`docs/agronomia/umbrales.md` §2.1). Toda lectura por debajo de 1639 sale como 100 %.

Con datos reales, esas constantes no sirven:

- **21-11, `nodo-lab-01`:** el suelo mojado leyó entre 509 y 1367 de ADC y el 58 % de las
  lecturas quedó en 100 %.
- **25-11, `nodo-esp32-001`:** después de un riego a mano el ADC marcó entre 1168 y 1603, y las
  109 lecturas desde ese momento quedaron en 100 % exacto. Un 100 % pegado engaña al modelo de
  riego, dispara «Suelo saturado» y, a las 24 h, la alerta de sonda saturada del detector.

Cada sonda, su cable y su alimentación dan un ADC distinto: una constante común no alcanza, y
cambiarla exige ir a la finca a reprogramar el nodo. Se pidió además que el sistema sea casi
automático y se ajuste solo con los datos.

| Opción | A favor | En contra |
|---|---|---|
| **El servidor guarda la calibración de cada nodo, la ajusta sola y calcula el % desde `soil_adc_raw`** | Se corrige desde la web sin ir a la finca. Se ajusta sola. El histórico se puede recalcular | El % que guarda el core deja de ser el del nodo |
| Campos «ADC seco» y «ADC mojado» en el portal del nodo (NVS) | No cambia la arquitectura | Hay que ir al nodo para recalibrar; el histórico queda mal; no se ajusta sola |
| Medir la sonda y cambiar las constantes | Lo más pequeño | Vuelve a pasar con cada sonda nueva |

## Decisión

- **Cada nodo tiene su calibración** en el core (dominio `telemetry`): ADC seco, ADC mojado, de
  dónde salió (`firmware`, `auto` o `manual`), quién la cambió y cuándo. Sin calibración propia
  se usan los valores del firmware, así que nada cambia para un nodo nuevo.
- **El core calcula `soil_moisture_pct`** de cada lectura desde `soil_adc_raw` con la calibración
  del nodo, con la misma fórmula del firmware y recortado a 0-100. El % que manda el nodo se
  sigue validando con el contrato, pero no es el que se guarda si llegó el ADC. El firmware no
  cambia.
- **Ajuste automático del punto mojado.** Una tarea programada (la de la recomendación, cada
  30 min) mira el ADC de los últimos 14 días del nodo, sin los 4095 (sonda suelta o al aire), y
  si lo más mojado medido de forma sostenida (percentil 1, con un mínimo de lecturas) está por
  debajo del punto mojado actual, lo baja hasta ahí. Así un suelo regado nunca queda pegado en
  100 % por una calibración vieja. El punto mojado solo baja: una sonda que se secó no lo sube.
  Nunca baja de 400 de ADC: por debajo suele ser un corto o agua con sales (fertirriego), y
  aprenderlo haría leer todo el suelo más seco y regar de más.
- **El punto seco no se aprende solo.** El ADC más alto que mide una sonda enterrada es «lo más
  seco que estuvo ese suelo», no el suelo seco; aprenderlo estiraría cualquier suelo húmedo
  hasta 0 %. Queda en 4095 (sonda al aire) salvo que alguien lo mida y lo cambie.
- **Corrección a mano desde la web** (solo `admin`): ver la calibración, cambiarla o volver a la
  automática. Una calibración `manual` no se toca sola. Volver a la automática parte de la de
  fábrica y aprende solo de las lecturas que lleguen después, para no reaprender un valor malo.
- **Recalcular el histórico:** al cambiar la calibración, el core recalcula en la base, con una
  sola sentencia, el % de las lecturas guardadas que tienen `soil_adc_raw`. Las alertas ya creadas no se reescriben.

## Lo que esta decisión no hace

- **No cambia solos los umbrales del detector `quality` ni del riego.** El ADR 0013 pide que el
  ML solo avise mientras no haya etiquetas reales. Las respuestas a «¿Acertó este aviso?» se
  guardan para medir el detector y ajustar sus umbrales en una versión nueva, revisada y con su
  evaluación (`docs/ml/calidad-lectura.md`), no en caliente.

## Consecuencias

- Tabla nueva con su migración y RLS, un cálculo nuevo en el core al guardar cada lectura y una
  tarea más en la corrida de cada 30 min.
- El porcentaje de AvoNitor puede diferir del que imprime el nodo por el puerto serie; la ficha
  del nodo muestra la calibración que se está usando.
- `docs/agronomia/umbrales.md` §2.1 y `docs/hardware/README.md` dejan de ser la calibración de
  todos los nodos y pasan a ser el valor de partida.
- Si el ajuste automático se equivoca (por ejemplo, la sonda quedó en un charco), se corrige
  con una calibración `manual` desde la web.
