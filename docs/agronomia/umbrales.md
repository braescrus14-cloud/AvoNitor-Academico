# Umbrales agronómicos para el riego del aguacate en Santander: Hass, Lorena y Criollo

Componente de riego de AvoNitor (RF-11 / `ml/configs/irrigation.yaml`). Variedades: **Hass**, **Lorena** y
**Criollo** (aguacate común o de semilla). Hass tiene literatura colombiana propia; Lorena y Criollo, casi solo la
de su raza (antillana). Lo que no existe en la literatura se dice en la [sección 7](#7-vacíos-de-la-literatura-para-lorena-y-criollo).

> [!NOTE]
> **Cómo leer este documento.** No todo lo que aparece aquí está respaldado por una fuente. Cada cifra
> lleva su origen:
> - **Fuente con página:** la cifra aparece en la página citada.
> - **[MEDIDO]:** medido por el equipo con el nodo.
> - **[EXPERIMENTAL]:** valor que usa hoy el firmware para probar; no está validado en campo.
> - **[PROPUESTO]:** nombre o regla que se propone y que aún no existe en el repositorio.
> - **[PROVISIONAL - sin fuente, por calibrar/validar]:** hipótesis de trabajo sin respaldo bibliográfico.
> - **[POR CONFIRMAR]:** la fuente existe, pero falta comprobar la página o que diga exactamente eso.
> - **[POR RAZA (antillana), no específico de la variedad]** (en las tablas, **[POR RAZA]**): la fuente da el valor
>   para la raza antillana, a la que pertenece Lorena y, por lo general, el Criollo; no hay un estudio de la
>   variedad que lo confirme.
> - **[SIN FUENTE - POR VALIDAR EN CAMPO]:** no se encontró ninguna cifra publicada para esa variedad y esa variable;
>   la celda no trae un valor y hay que medirlo.

---

## 1. Resumen del agroecosistema por variedad

### 1.1. Hass

| Atributo | cv. Hass | Fuente |
| :--- | :--- | :--- |
| **Origen racial** | Predominantemente guatemalteco (85-90 %) con 10-15 % de genes mexicanos. | Bernal Estrada & Díaz Díez (2020), cap. I, p. 127. |
| **Altitud** | Clima frío moderado, 1.800-2.600 m s. n. m. (en Santander se asume 1.800-2.400 m). | Cap. I, p. 129 (rango general en Colombia). Rango para Santander: [POR CONFIRMAR]. |
| **Subregiones de Santander** | Soto Norte (California, Charta, Suratá, Matanza), Guanentá (San Gil alto, Mogotes, Charalá), Comunera alta y Vélez alto. | [POR CONFIRMAR] (sin fuente citada). |
| **Suelos** | Andisoles (ceniza volcánica con alófana e imogolita) e Inceptisoles de ladera. En suelos de clima frío: pH 4,5-5,5, alta fijación de fosfatos por alófana e imogolita. | Tamayo Vélez & Osorio Vega (2020), cap. IV, pp. 411-412. |
| **Textura** | En Andisoles (Hapludands) de zonas Hass la textura **al tacto** es franco-arenosa, con densidad aparente 0,5-1,09 g/cm³ y porosidad total 58-74 %. Que se trate de «pseudo-arenas» (microagregados que en laboratorio darían una textura más fina) es [POR CONFIRMAR]. | Dorado Guerra et al. (2017), cap. III, «Suelos», pp. 34-41 (Morales, Herveo y Rionegro; no Santander). |
| **Precipitación anual** | Referencia general: 1.200-1.600 mm bien distribuidos. Régimen bimodal andino (lluvias mar-may y sep-nov). | Cap. I, p. 192 (referencia general). Valores y régimen para Santander: IDEAM (2018) [POR CONFIRMAR]. |
| **Coeficiente de cultivo (Kc)** | Kc ini = 0,60; Kc mid = 0,85; Kc end = 0,75 (aguacate sin cobertura). | Allen et al. (1998), FAO-56, cuadro 12. |
| **Evapotranspiración del cultivo (ETc)** | Del orden de 3-4 mm/día (ejemplo de cálculo con Kc = 0,85: 3,06-3,74 mm/día). El rango 2,5-4,0 mm/día para Santander es [POR CONFIRMAR]. | Dorado Guerra et al. (2017), tabla 3, p. 31. |
| **Biología floral y frío** | Grupo floral A. Menos sensible al frío que Ettinger y Fuerte. | Cap. I, pp. 127-128. |

### 1.2. Lorena y Criollo

El Criollo no es una variedad definida: es el aguacate común o de semilla, «típico de la raza antillana» (cap. I,
p. 169), pero el mismo manual dice que hay «una gran cantidad de genotipos criollos, producto del cruce entre las
diferentes razas» (cap. I, p. 81). Por eso los valores por raza se aplican al Criollo con más reserva que a Lorena.

| Atributo | cv. Lorena | Criollo (común o de semilla) | Fuente |
| :--- | :--- | :--- | :--- |
| **Origen racial** | Raza antillana (*P. americana* var. *americana*). Seleccionada en la finca Lorena, Palmira (Valle del Cauca), en 1957, posiblemente de la variedad antillana Trapp. | Típico de la raza antillana; puede ser un cruce entre razas. | Lorena: cap. I, p. 162 (tabla 1.14) y p. 164; Rebolledo-Roa et al. (2023), p. 37. Criollo: cap. I, pp. 81 y 169. |
| **Altitud** | Tabla 1.18: pisos de 500-1.200 y 1.200-1.800 m s. n. m. Buen comportamiento hasta 1.500 m en zonas cafeteras. Rango de adaptación de 0 a 1.500 m. | 0-800 m, piso térmico cálido; en el trópico, por debajo de 1.000 m [POR RAZA (antillana), no específico de la variedad]. | Lorena: cap. I, pp. 164 y 193-194; Rebolledo-Roa et al. (2023), p. 46. Raza: cap. I, pp. 162 y 193. |
| **Zonas en Santander** | [SIN FUENTE - POR VALIDAR EN CAMPO]: no se encontró zonificación de UPRA ni de AGROSAVIA para Lorena en Santander. Una tesis de la UIS la nombra entre las variedades de San Vicente de Chucurí [POR CONFIRMAR: solo se leyó el resumen del repositorio]. | Santander está entre los cuatro departamentos (con Bolívar, Cesar y Tolima) que suman el 80 % del área de aguacate criollo del país. Zona de referencia: San Vicente de Chucurí, 693 m s. n. m., 24-28 °C de media anual y 1.500-2.500 mm de lluvia. | Criollo: cap. I, p. 88 (cita a Mejía, 2017); Finagro (2020), sección II, p. 1. Lorena: Amaya Corena & Becerra Vanegas (2014). |
| **Suelos** | En el ensayo de Monterrey (Casanare, 540-598 m): suelos superficiales, de textura gruesa, fuertemente ácidos y de baja fertilidad (Oxisoles, Entisoles e Inceptisoles). | Los requisitos generales de la especie: buen drenaje, profundidad efectiva y nivel freático por encima de 1,0 m, texturas livianas. La raza antillana es la más tolerante a la salinidad del suelo. | Vargas-Martínez et al. (2025), p. 3; cap. I, p. 197; Finagro (2020), p. 1; Rebolledo-Roa et al. (2023), p. 37. |
| **Precipitación anual** | Referencia por raza: por debajo de 1.000 mm/año [POR RAZA (antillana), no específico de la variedad]. En la práctica se cultiva con más: 2.598,77 mm/año, régimen monomodal, en Monterrey (Casanare). | Referencia por raza: por debajo de 1.000 mm/año [POR RAZA]. San Vicente de Chucurí: 1.500-2.500 mm. | Cap. I, p. 192; Vargas-Martínez et al. (2025), pp. 1 y 3; Finagro (2020), p. 1. |
| **Coeficiente de cultivo (Kc)** | FAO-56 trae un solo Kc para el aguacate, sin razas ni variedades: se usan los mismos valores de Hass. | Igual que Lorena. | Allen et al. (1998), cuadro 12. |
| **Biología floral y ciclo** | Grupo floral B; fruto de 430 g y 9 % de grasa. Hasta tres floraciones al año; el fruto no se almacena en el árbol. Cosecha 22-28 semanas después de la floración (en ramas anilladas); 5-8 meses de floración a cosecha. En Casanare, el fruto se formó 150-157 días después de la antesis. | De la floración a la madurez fisiológica, unos seis meses [POR RAZA]. | Cap. I, pp. 162, 165 y 266; Rebolledo-Roa et al. (2023), pp. 37 y 46; Vargas-Martínez et al. (2025), p. 1. |

### 1.3. Raíces e hipoxia (las tres variedades)

- La mayoría de las raicillas alimentadoras (80-90 %) está en los primeros 60 cm del suelo, aunque la raíz
  principal puede pasar de 1 m (Bernal Estrada & Díaz Díez, 2020, cap. I, p. 95). Por eso la sonda de humedad
  se instala en la zona de raíces superficial.
- **Suelos:** el aguacate necesita suelos muy bien drenados, de profundidad efectiva y nivel freático por debajo
  de 1,0 m, y con texturas livianas (cap. I, p. 197). En ladera se suele sembrar en camellones para favorecer el
  drenaje [POR CONFIRMAR la altura de 30-50 cm].
- **Hipoxia radicular:** las raíces necesitan un contenido de aire en el suelo superior al 17-20 % a capacidad de
  campo (óptimo cercano al 30 %) (Ferreyra & Sellés, 2007; Ferreyra et al., 2011) [POR CONFIRMAR páginas]. El
  aguacate es muy sensible al encharcamiento, que produce asfixia radical y favorece a *Phytophthora cinnamomi*
  (cap. I, p. 192). En Colombia, Hass se injerta a menudo sobre portainjertos criollos (Cañas-Gutiérrez et al.,
  2022).

> [!NOTE]
> **Alcance de AvoNitor:** según el RF-11 y `ml/configs/irrigation.yaml`, el sistema solo da una recomendación
> binaria de riego (`irrigation_recommended`). El diagnóstico de plagas y enfermedades (*Phytophthora
> cinnamomi*, antracnosis, roña) y la prescripción de agroquímicos están **fuera del alcance**.

---

## 2. Variables y umbrales por variedad

Se separan las magnitudes agronómicas (con su fuente, cuando la hay) de los umbrales operativos de los sensores
del nodo, que son provisionales hasta calibrarlos en campo. Los umbrales del sensor de suelo (`soil_moisture_pct`
del YL-100) no tienen equivalente en la literatura para ninguna variedad: son los mismos para Hass, Lorena y
Criollo y se calibran en cada finca. La luz del nodo (`light_detected`) solo dice si hay luz o no (2.4).

### 2.1. Humedad del suelo (ψm, θv y `soil_moisture_pct`)

| Variable | Rango óptimo | Alerta | Crítico / bloqueo | Notas | Fuente |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Potencial matricial ψm** (kPa) | 10-25 kPa (capacidad de campo con aire ≥ 20-30 %). | 25-35 kPa: se agota el agua fácilmente disponible; regar antes de 35 kPa. | **Saturación:** < 10 kPa (aire < 17 %).<br>**Déficit severo:** > 35 kPa. | En camellones de ladera con drenaje rápido se recarga hacia 30-35 kPa para no agotar el bulbo superficial. | Umbrales de ψm: [PROVISIONAL - sin fuente, por calibrar/validar]. Aire del suelo: Ferreyra & Sellés (2007); Ferreyra et al. (2011) [POR CONFIRMAR páginas]. Silber et al. (2012), en lisímetros: el riego de alta frecuencia redujo el estrés hídrico y la caída de frutillos (no da umbrales de ψm). |
| **Contenido volumétrico θv** (% m³/m³) | 32-42 %. | 25-32 %. | **Déficit:** < 25 %.<br>**Saturación:** > 45 %. | Los Andisoles retienen más agua total por su baja densidad aparente. | [PROVISIONAL - sin fuente, por calibrar/validar]. Densidad aparente y porosidad de referencia: Dorado Guerra et al. (2017), pp. 34-41. |
| **`soil_moisture_pct`** del nodo (%, YL-100) | 65-85 %. | 45-65 %. | **Regar (`1`):** ≤ 45 %.<br>**Bloqueo por saturación (`0`):** ≥ 90 %. | Umbrales para etiquetar el dataset del modelo. El firmware usa hoy otros valores (ver 2.1.1). | [PROVISIONAL - sin fuente, por calibrar/validar]. |

**Lorena y Criollo.** No se encontró ninguna cifra publicada de ψm, θv ni de humedad del suelo para Lorena, para el
aguacate criollo ni para la raza antillana. Las tres filas de la tabla se usan igual para las tres variedades
[SIN FUENTE - POR VALIDAR EN CAMPO]. Dos hechos con fuente que sí tocan el riego:

- **El déficit hídrico induce la floración de Lorena.** En Palmira, en plantas en matera y condiciones
  semicontroladas, los periodos de déficit hídrico aumentaron hasta en 34,25 % las yemas que formaron
  inflorescencias, y 20 días de déficit acortaron el desarrollo floral de 119 a 98 días (Burbano Díaz, 2023,
  resumen). En Casanare, el crecimiento vegetativo y reproductivo empezó con las lluvias, y los autores asocian la
  floración de Lorena con periodos secos seguidos de lluvia (Vargas-Martínez et al., 2025, pp. 1 y 7). Un riego que
  mantenga el suelo siempre húmedo antes de la floración podría restarle flores a Lorena; cuánto déficit y durante
  cuántos días no está publicado [SIN FUENTE - POR VALIDAR EN CAMPO].
- **La raza antillana es la más tolerante a la salinidad del suelo** (Rebolledo-Roa et al., 2023, p. 37). No
  cambia el umbral, pero el YL-100 es resistivo y su lectura cambia con las sales disueltas (sección 3), así que la
  calibración de cada finca es la misma tarea en las tres variedades.

#### 2.1.1. Calibración del YL-100 y umbrales que usa hoy el firmware

**Calibración inicial [MEDIDO]** (firmware v1.5, en C++), con ADC de 12 bits (0-4095):

| Constante | Valor | Significado |
| :--- | :--- | :--- |
| `ADC_SECO` | 4095 | Lectura con la sonda en seco (0 %). |
| `ADC_HUMEDO` | 1639 | Lectura con la sonda en agua (100 %). |

```
soil_moisture_pct = (4095 − adc) · 100 / (4095 − 1639)
```

El contrato `telemetry.v2` exige `soil_moisture_pct` entre 0 y 100; una lectura por debajo de 1639 daría más de
100 % y debe recortarse: el firmware nuevo la deja entre 0 y 100 % (`soilMoisturePct` en
`firmware/sensor-node/src/sensors/sensor_math.cpp`). La calibración se hizo con dos puntos (seco y en
agua), no contra gravimetría en el suelo de la finca, así que sirve para convertir la lectura, no para decir qué
porcentaje es capacidad de campo.

Estos valores son **el punto de partida de cada nodo**, no la calibración de todos (ADR 0015): el
core guarda la de cada nodo (`soil_calibrations`), calcula el porcentaje desde `soil_adc_raw` y
baja solo el punto mojado cuando el suelo se moja más de lo que admite (el 25-11, en
`nodo-esp32-001`, el suelo regado leyó 1168-1603 y quedaba pegado en 100 %). Un `admin` puede
corregirla en la ficha del nodo.

**Histéresis del riego [EXPERIMENTAL]** (firmware v1.5): activa el riego cuando `soil_moisture_pct ≤ 30 %` y lo
detiene cuando `soil_moisture_pct ≥ 85 %`, en ambos casos tras **3 lecturas consecutivas**.

**Diferencia con este documento.** Los umbrales de la tabla 2.1 (regar con ≤ 45 %, saturación con ≥ 90 %) son una
hipótesis para etiquetar el dataset del modelo (sección 4). La histéresis 30 % / 85 % es la del prototipo v1.5; el
firmware nuevo no decide el riego: lo ordena el core, y en modo automático solo riega si el modelo lo recomienda y
el suelo está por debajo del disparo del nodo (`soil_moisture_trigger_pct`, 45 % por defecto;
`packages/core/src/avonitor_core/domains/irrigation/automatic.py`). Ninguno de los umbrales está validado: ambos se ajustan en campo comparando la lectura del
YL-100 con gravimetría o tensiometría en cada finca, y cuando se ajusten deben quedar iguales en el firmware y en
las reglas de etiquetado.

---

### 2.2. Temperatura del aire (`air_temperature_c`, °C)

> [!IMPORTANT]
> 1. La columna de rango crítico dice **«bloqueo solo por frío»** porque el calor diurno (≥ 28-32 °C) es un
>    riesgo fisiológico, pero **no bloquea el riego**: con el suelo seco, obliga a regar para sostener la
>    transpiración.
> 2. **Con DHT22** (sensor del nodo): rango -40 a 80 °C y exactitud ±0,5 °C. El umbral de helada de Hass
>    (≤ 2,0 °C) queda fuera de su margen de error: una lectura de 2,0 °C corresponde a 1,5-2,5 °C reales, así que
>    basta una guarda pequeña (p. ej. ≤ 2,5 °C).
> 3. **Con DHT11** (alternativa): rango 0 a 50 °C y exactitud ±2,0 °C. El umbral de helada **queda dentro de su
>    margen de error** (una lectura de 2,0 °C corresponde a 0,0-4,0 °C reales), por lo que se usa una guarda de
>    ≤ 4,0 °C. El DHT11 no mide bajo cero.
> 4. **La guarda es el umbral más el error del sensor** (+0,5 °C con DHT22, +2,0 °C con DHT11). Para Lorena y
>    Criollo el umbral de frío es 4,0 °C, así que la guarda queda en ≤ 4,5 °C (DHT22) y ≤ 6,0 °C (DHT11).

| Variedad | Rango óptimo | Alerta | Crítico (bloqueo solo por frío) | Notas | Fuente |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Hass, día y noche** | **Media:** 14-24 °C.<br>**Diurna:** 18-25 °C.<br>**Nocturna:** 10-15 °C. | **Calor diurno:** 25-28 °C.<br>**Frío nocturno:** 4-10 °C (altera la dicogamia de la flor tipo A). | **Calor (no bloquea):** > 28 °C (crítico ≥ 30-32 °C: cierre estomático y caída de fruto joven).<br>**Bloqueo por helada (`0`):** ≤ 2,0 °C (guarda con DHT22: ≤ 2,5 °C; con DHT11: ≤ 4,0 °C). | En las partes altas de Soto Norte y Vélez (2.200-2.400 m) hay descensos nocturnos cercanos a 2-4 °C en ene-feb; en los cañones de Guanentá se llega a 28-29 °C al mediodía [POR CONFIRMAR]. | Rangos óptimo y de alerta: Schaffer et al. (2013), pp. 168-199 [POR CONFIRMAR página]. Calor: FAO (2023), p. 2 (sobre 30 °C, maduración irregular y oscurecimiento de la pulpa). Frío: la raza mexicana soporta hasta 2,2 °C (cap. I, p. 186) y Hass es menos sensible al frío que Ettinger y Fuerte (cap. I, p. 128); el umbral de 2,0 °C para Hass es [POR CONFIRMAR]. |
| **Lorena** | **Media:** 18-26 °C.<br>**Diurna y nocturna:** [SIN FUENTE - POR VALIDAR EN CAMPO]. | **Frío:** < 18 °C (fuera del rango de adaptación; en zonas frías del trópico la raza antillana cuaja muy poco o no cuaja).<br>**Calor:** > 26 °C (fuera del rango de adaptación). | **Calor (no bloquea):** sin límite crítico publicado [SIN FUENTE - POR VALIDAR EN CAMPO].<br>**Bloqueo por frío (`0`):** ≤ 4,0 °C: los árboles de raza antillana mueren entre 2,2 y 4 °C [POR RAZA (antillana), no específico de la variedad] (guarda con DHT22: ≤ 4,5 °C; con DHT11: ≤ 6,0 °C). | Por encima de 26 °C no hay daño documentado para Lorena: en Monterrey (Casanare, 27 °C de media) el fruto se formó con 26-34 °C. Se toma el extremo alto del rango letal (4 °C) para que el bloqueo actúe antes del daño [PROPUESTO]. | Óptimo: Rebolledo-Roa et al. (2023), p. 46 (Lorena); cap. I, pp. 162 y 186 (raza). Frío: cap. I, pp. 162 y 186. Casanare: Vargas-Martínez et al. (2025), pp. 1 y 8. |
| **Criollo** | **Media:** 18-26 °C [POR RAZA (antillana), no específico de la variedad].<br>**Diurna y nocturna:** [SIN FUENTE - POR VALIDAR EN CAMPO]. | Igual que Lorena [POR RAZA]. | **Calor (no bloquea):** [SIN FUENTE - POR VALIDAR EN CAMPO].<br>**Bloqueo por frío (`0`):** ≤ 4,0 °C [POR RAZA] (guardas iguales a Lorena). | San Vicente de Chucurí, la zona criolla de referencia, tiene 24-28 °C de media anual, por encima del techo del rango por raza. Un criollo híbrido puede tolerar más frío que uno antillano; el umbral de 4,0 °C es el conservador. | Cap. I, pp. 81, 162 y 186; Finagro (2020), p. 1. |

---

### 2.3. Humedad relativa (`air_humidity_pct`, %)

| Variedad | Rango óptimo | Alerta | Crítico | Notas | Fuente |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Hass** (DHT22: 0-100 %, ±2-5 %; DHT11: 20-90 %, ±5 %) | 65-80 % (déficit de presión de vapor, VPD, de 0,6-1,2 kPa). | **Seco:** 50-65 % (sube el VPD, cierre estomático parcial).<br>**Muy húmedo:** 80-90 %. | **Desecación:** < 50 % (VPD > 1,5-2,0 kPa; deshidratación del estigma y caída de flores).<br>**Muy húmedo:** ≥ 90 % (VPD cercano a 0). | La nubosidad orográfica de la tarde en Vélez y Soto Norte reduce la transpiración [POR CONFIRMAR]. Con DHT11, una lectura de 90 % es su tope físico e indica atmósfera posiblemente saturada. | Rangos: [PROVISIONAL - sin fuente, por calibrar/validar]; Schaffer et al. (2013) [POR CONFIRMAR]. Cualitativo: la raza mexicana es la más adaptada a baja humedad, luego la guatemalteca y por último la antillana (cap. I, p. 192). |
| **Lorena** | Sin cifra: «alta humedad relativa» [SIN FUENTE - POR VALIDAR EN CAMPO para el rango]. | [SIN FUENTE - POR VALIDAR EN CAMPO]. | [SIN FUENTE - POR VALIDAR EN CAMPO]. | En Monterrey (Casanare) se cultiva con 90 % de humedad relativa media, así que el «muy húmedo ≥ 90 %» de Hass no sirve para Lorena. Con DHT11, 90 % es su tope. | Rebolledo-Roa et al. (2023), p. 46; Vargas-Martínez et al. (2025), p. 1. |
| **Criollo** | Sin cifra: la raza antillana es la más adaptada a alta humedad relativa y es «la raza menos resistente a bajas temperaturas y humedad» [POR RAZA (antillana), no específico de la variedad]. | [SIN FUENTE - POR VALIDAR EN CAMPO]. | [SIN FUENTE - POR VALIDAR EN CAMPO]. | Igual que Lorena. | Cap. I, p. 192; Rebolledo-Roa et al. (2023), p. 37. |

---

### 2.4. Luz (`light_detected` y PAR)

| Variable | Rango óptimo | Alerta | Crítico | Notas | Fuente |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **PAR** (µmol·m⁻²·s⁻¹) | 600-1.200 (saturación de hoja individual en 500-700 y de dosel en 1.000-1.200). | **Sombra:** 200-600.<br>**Alta:** 1.200-1.600. | **Sombra crítica:** < 200 (punto de compensación en 20-40).<br>**Fotoinhibición:** > 1.600. | En zonas altas la radiación de la mañana es intensa antes de la nubosidad de la tarde. | Valores: Schaffer et al. (2013) [POR CONFIRMAR página]. Cualitativo: hojas tolerantes a la sombra, bajo punto de compensación, riesgo de quemadura de sol (cap. I, pp. 197-198 y 268-269). |

> [!NOTE]
> La luz del nodo es la salida digital `DO` del módulo LDR (`light_detected`: `true` = hay luz). Solo distingue
> día y noche con el umbral que fija el potenciómetro del módulo: no mide lux ni PAR, así que **con este sensor no
> hay umbral agronómico de luz utilizable**.

**Lorena y Criollo.** No se encontraron valores de PAR ni de lux por raza ni por variedad
[SIN FUENTE - POR VALIDAR EN CAMPO]. Lo cualitativo de la especie (hojas tolerantes a la sombra y riesgo de
quemadura de sol, cap. I, pp. 197-198) vale para todas.

---

### 2.5. pH del suelo (registro manual de laboratorio o campo)

| Variedad | Rango óptimo | Alerta | Crítico | Notas | Fuente |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Hass** | pH 5,5-6,5 (más estrecho, 5,5-6,0, por la disponibilidad de P y elementos menores y la eficiencia de la fertilización con amonio). | **Acidez moderada:** 5,0-5,5.<br>**Neutro a levemente alcalino:** 6,5-7,2. | **Acidez crítica:** < 5,0 (toxicidad por Al³⁺ y Mn²⁺, fijación de P en Andisoles; requiere encalado).<br>**Alcalinidad:** > 7,2 (deficiencias de Fe y Zn). | Los suelos de clima frío en Colombia suelen tener pH 4,5-5,5 y el aluminio puede llegar al 60 % de la CIC, por lo que el encalado es común. | Óptimo y encalado: cap. IV, p. 442; cap. I, p. 197 (5,5-6,5 y deficiencias de Fe y Zn en suelos alcalinos). Suelos de clima frío: cap. IV, p. 411. Límites de alerta y crítico: [PROVISIONAL - sin fuente, por calibrar/validar]. |
| **Lorena y Criollo** | pH 5,5-6,5, valor general de la especie (no hay uno por raza ni por variedad). Como recomendación general, otra fuente da 5-7. | Los mismos límites de Hass. | Los mismos límites de Hass. | En Casanare, Lorena crece en suelos fuertemente ácidos y de baja fertilidad. La raza antillana es la más tolerante a la salinidad. | Óptimo: cap. I, p. 197; Rebolledo-Roa et al. (2023), p. 103 (cita a Samson, 1986). Casanare: Vargas-Martínez et al. (2025), p. 3. Salinidad: Rebolledo-Roa et al. (2023), p. 37. Alerta y crítico: [PROVISIONAL - sin fuente, por calibrar/validar]. |

---

### 2.6. Lluvia y probabilidad de lluvia

El nodo no tiene pluviómetro. La lluvia **no viene de `telemetry.v2`**: la trae el core desde la **API de Open-Meteo**
(`packages/core/src/avonitor_core/integrations/weather.py`) y es **precipitación modelada** por grilla y pronóstico
numérico, no lluvia observada en la finca.

Se usan dos magnitudes, que no deben compartir nombre. No se usa la lámina de lluvia prevista en mm: la regla de
lluvia del sistema solo mira la probabilidad (DEC-004 de [`requisitos.md`](../requisitos.md)).

| Nombre | Qué es | Estado en el repositorio |
| :--- | :--- | :--- |
| `precipitation_mm` | Lluvia modelada **acumulada en las últimas 24 h**. | Está en `ml/configs/irrigation.yaml`, que no define su ventana; no está en `contracts/`. La ventana de 24 h pasadas es [PROPUESTO]. |
| `precipitation_probability_pct` | Probabilidad de lluvia del pronóstico. | Está en `ml/configs/irrigation.yaml`. |

| Variable | Rango óptimo | Alerta | Crítico / bloqueo de riego | Notas | Fuente |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`precipitation_mm`** (mm, 24 h pasadas) | 4-15 mm. | 0-4 mm: la lluvia no cubre la ETc del día. | **Bloqueo (`0`):** `precipitation_mm >= 15.0`. | En ladera parte del aguacero se pierde por escorrentía y la lluvia es modelada por celda, así que el bloqueo siempre se cruza con `soil_moisture_pct`. | Umbrales de 4 y 15 mm: [PROVISIONAL - sin fuente, por calibrar/validar]. Método de referencia: en el balance hídrico no se riega el día en que la precipitación efectiva supera la ETc (Dorado Guerra et al., 2017, pp. 29-31). |
| **`precipitation_probability_pct`** (%) | < 40 %: la decisión depende del sensor de suelo. | 40-70 %. | **Bloqueo preventivo (`0`):** `precipitation_probability_pct >= 70.0`, sin umbral de mm previstos. Es la regla del sistema (RF-16, DEC-004): inhibe el riego automático; en el manual solo avisa. | Evita regar justo antes de los aguaceros de la tarde en Soto Norte y Vélez [POR CONFIRMAR]. | Umbral de 70 %: decidido por la coordinación (DEC-004); [PROVISIONAL - sin fuente agronómica, por calibrar/validar]. |

**Lorena y Criollo.** No hay umbrales diarios de lluvia por raza ni por variedad: los bloqueos de la tabla se usan
igual para las tres [SIN FUENTE - POR VALIDAR EN CAMPO]. La única cifra por raza es anual (antillana: por debajo de
1.000 mm/año, cap. I, p. 192) y no coincide con las zonas donde se cultivan (2.598,77 mm/año en Monterrey, Casanare;
1.500-2.500 mm en San Vicente de Chucurí), así que no se usa como umbral. El método sí es común: se riega cuando la
ETc supera la precipitación efectiva (Rebolledo-Roa et al., 2023, p. 203; Dorado Guerra et al., 2017, pp. 29-31),
con el mismo Kc de FAO-56 para las tres variedades.

---

## 3. Hardware del nodo y alineación con los contratos

| Variable | Sensor o fuente | Limitaciones |
| :--- | :--- | :--- |
| **`soil_moisture_pct`** y **`soil_adc_raw`** | **YL-100** resistivo en **GPIO34** (ADC1, 12 bits: 0-4095). | Mide la resistencia entre dos electrodos, que depende del agua libre y de los iones disueltos: **no es capacitivo**. Es sensible a la salinidad, a la fertilización y a la corrosión. Calibración en 2.1.1. |
| **`light_detected`** | **Módulo LDR**, salida digital `DO` a **GPIO16** (`LOW` = hay luz). | Solo dice si hay luz o no, con el umbral del potenciómetro del módulo; no mide lux ni PAR (2.4). La salida `AO` no se conecta. |
| **`air_temperature_c`** | **DHT22** (alternativa: DHT11). | DHT22: -40 a 80 °C, ±0,5 °C. DHT11: 0 a 50 °C, ±2 °C, resolución 1 °C. |
| **`air_humidity_pct`** | **DHT22** (alternativa: DHT11). | DHT22: 0-100 %, ±2-5 %. DHT11: 20-90 %, ±5 %; no registra más de 90 %. |
| **`precipitation_mm`** | **API Open-Meteo** (no `telemetry.v2`). | Lluvia modelada acumulada 24 h (ver 2.6). |
| **`precipitation_probability_pct`** | **API Open-Meteo** (no `telemetry.v2`). | Probabilidad de lluvia en el horizonte del pronóstico (0-100 %). |
| **`irrigation_recommended`** | Variable objetivo (`target`). | Salida binaria del RF-11: `1` = regar, `0` = no regar o bloqueado. |


---

## 4. Lógica de decisión binaria del modelo de riego (RF-11)

Las reglas sirven para **etiquetar el dataset** del modelo. Usan solo las variables de `ml/configs/irrigation.yaml`.
R3 repite la regla de lluvia del sistema (RF-16): probabilidad ≥ 70 %, sin mm previstos. R2 solo etiqueta el
dataset (la lluvia ya caída moja el suelo); no es un corte de seguridad del riego.

> [!IMPORTANT]
> Los parámetros `soil_moisture_trigger_pct`, `soil_moisture_saturation_pct`, `cold_block_temp_c`,
> `rain_block_mm` y `forecast_prob_block_pct` ya están en la sección `labeling` de
> `ml/configs/irrigation.yaml`, por variedad (el valor de `crops.variety`: `hass`, `lorena` o `criollo`).
> La implementación que se usa es `ml/src/avonitor_ml/tasks/irrigation/labeling.py`. Para entrenar un solo modelo
> con las tres variedades se usa la guarda de frío más alta (4,5 °C con DHT22). El código de abajo
> queda como referencia, y los casos límite están en [`docs/ml/etiquetado.md`](../ml/etiquetado.md).
> Los valores son [PROVISIONAL - sin fuente, por calibrar/validar],
> salvo `cold_block_temp_c`, que sale de la sección 2.2. El riego real lo decide el core con el modelo, las reglas
> duras y el disparo por nodo (2.1.1), no esta regla.

Solo el bloqueo por frío cambia entre variedades: para el resto no hay fuente que distinga a Lorena o al Criollo de
Hass, así que se repite el valor provisional en vez de inventar uno distinto.

| Parámetro [PROPUESTO] | `variety = "hass"` | `variety = "lorena"` | `variety = "criollo"` |
| :--- | :---: | :---: | :---: |
| `soil_moisture_trigger_pct` | `45.0 %` | `45.0 %` | `45.0 %` |
| `soil_moisture_saturation_pct` | `90.0 %` | `90.0 %` | `90.0 %` |
| `cold_block_temp_c` | `2.0 °C` (guarda `2.5 °C` con DHT22; `4.0 °C` con DHT11) | `4.0 °C` [POR RAZA] (guarda `4.5 °C` con DHT22; `6.0 °C` con DHT11) | `4.0 °C` [POR RAZA] (guarda `4.5 °C` con DHT22; `6.0 °C` con DHT11) |
| `rain_block_mm` (lluvia de las últimas 24 h) | `15.0 mm` | `15.0 mm` | `15.0 mm` |
| `forecast_prob_block_pct` | `>= 70.0 %` (DEC-004) | Igual | Igual |

### Reglas en cascada

```pascal
// R1: Bloqueo por saturación del suelo (riesgo de asfixia radicular)
IF (soil_moisture_pct >= soil_moisture_saturation_pct) THEN
    irrigation_recommended = 0

// R2: Bloqueo por lluvia modelada acumulada en las últimas 24 h
ELSE IF (precipitation_mm >= rain_block_mm) THEN
    irrigation_recommended = 0

// R3: Bloqueo preventivo por lluvia probable (regla del sistema, RF-16 y DEC-004)
ELSE IF (precipitation_probability_pct >= forecast_prob_block_pct) THEN
    irrigation_recommended = 0

// R4: Bloqueo térmico solo por riesgo de helada
ELSE IF (air_temperature_c <= cold_block_temp_c) THEN
    irrigation_recommended = 0

// R5: Suelo con humedad suficiente
ELSE IF (soil_moisture_pct > soil_moisture_trigger_pct) THEN
    irrigation_recommended = 0

// R6: Riego por agotamiento del suelo (incluye días calurosos: el calor no bloquea)
ELSE
    irrigation_recommended = 1
```

### Implementación en Python

```python
import numpy as np
import pandas as pd

# [PROPUESTO] Parámetros aún no definidos en ml/configs/irrigation.yaml.
# Valores provisionales sin fuente, por calibrar en campo (docs/agronomia/umbrales.md).
# No hay fuente que los distinga por variedad, así que son los mismos para las tres.
SHARED_THRESHOLDS = {
    "soil_moisture_trigger_pct": 45.0,
    "soil_moisture_saturation_pct": 90.0,
    "rain_block_mm": 15.0,
    "forecast_prob_block_pct": 70.0,  # DEC-004 de docs/requisitos.md: solo la probabilidad
}

# Umbral de frío por variedad (sección 2.2). Lorena y Criollo: raza antillana, que muere
# entre 2,2 y 4 °C (Bernal Estrada & Díaz Díez, 2020, cap. I, p. 162); valor por raza.
VARIETY_THRESHOLDS = {
    "hass": {**SHARED_THRESHOLDS, "cold_block_temp_c": 2.0},
    "lorena": {**SHARED_THRESHOLDS, "cold_block_temp_c": 4.0},
    "criollo": {**SHARED_THRESHOLDS, "cold_block_temp_c": 4.0},
}

# Error del sensor de temperatura (°C): la guarda de helada es el umbral más este margen.
TEMPERATURE_SENSOR_ERROR_C = {"dht22": 0.5, "dht11": 2.0}


def label_irrigation_dataset(
    df: pd.DataFrame, temperature_sensor: str = "dht22", variety: str = "hass"
) -> pd.DataFrame:
    """Etiqueta el dataset con la variable objetivo binaria 'irrigation_recommended' (RF-11).

    Usa columnas de ml/configs/irrigation.yaml:
      - soil_moisture_pct, air_temperature_c (del nodo, telemetry.v2)
      - precipitation_mm (lluvia modelada de las últimas 24 h, Open-Meteo)
      - precipitation_probability_pct (Open-Meteo)
    'variety' es el valor de crops.variety del cultivo ('hass', 'lorena' o 'criollo').
    """
    variety_key = variety.strip().lower()
    if variety_key not in VARIETY_THRESHOLDS:
        raise ValueError(f"Variedad sin umbrales: {variety}. Use 'hass', 'lorena' o 'criollo'.")
    if temperature_sensor not in TEMPERATURE_SENSOR_ERROR_C:
        raise ValueError(
            f"Sensor de temperatura no soportado: {temperature_sensor}. Use 'dht22' o 'dht11'."
        )
    params = VARIETY_THRESHOLDS[variety_key]
    cold_limit_c = params["cold_block_temp_c"] + TEMPERATURE_SENSOR_ERROR_C[temperature_sensor]

    # Si el suelo está en o bajo el umbral de recarga, ya está por debajo de la saturación.
    should_irrigate = (
        (df["soil_moisture_pct"] <= params["soil_moisture_trigger_pct"])
        & (df["air_temperature_c"] > cold_limit_c)
        & (df["precipitation_mm"] < params["rain_block_mm"])
        & (df["precipitation_probability_pct"] < params["forecast_prob_block_pct"])
    )

    result = df.copy()
    result["irrigation_recommended"] = np.where(should_irrigate, 1, 0)
    return result
```

### Variables derivadas propuestas (sin cambiar `contracts/`)

Las variables de ventana temporal **no existen en `contracts/schemas/telemetry.v2.json`**. Se proponen
[PROPUESTO] como variables derivadas en el preprocesamiento (ventana deslizante en la base de datos, sin cambiar el
mensaje MQTT del nodo). El dataset v2 ya las usa (`temporal_features` de `ml/configs/irrigation.yaml`,
[`docs/ml/simulacion.md`](../ml/simulacion.md)); `soil_saturation_hours` está entre ellas y la lluvia se suma en 72 h:

* `soil_saturation_hours`: horas seguidas con `soil_moisture_pct >= 90.0`, para distinguir un pico después del
  riego de una saturación sostenida asociada a hipoxia radicular (≥ 12 h [POR CONFIRMAR]; Ferreyra et al., 2011).
* `precipitation_48h_mm`: suma móvil de `precipitation_mm` en las últimas 48 h (≥ 25,0 mm
  [PROVISIONAL - sin fuente, por calibrar/validar]).

---

## 5. Apéndice: propuesta multiclase (fuera del alcance binario actual)

El RF-11 y `ml/configs/irrigation.yaml` son **binarios (`0` / `1`)**. Para experimentos futuros, la decisión
podría separarse en 4 estados [PROPUESTO], todos con umbrales [PROVISIONAL - sin fuente, por calibrar/validar]:

* **`0` (`NO_IRRIGATION`):** suelo en rango óptimo, lluvia reciente o prevista, o bloqueo por frío.
* **`1` (`MAINTENANCE_IRRIGATION`):** agotamiento moderado (`35% < soil_moisture_pct <= 45%`).
* **`2` (`URGENT_IRRIGATION`):** déficit severo (`soil_moisture_pct <= 35%`) o demanda evaporativa extrema
  (`air_temperature_c > 28 °C` y `air_humidity_pct < 50%`).
* **`3` (`DRAINAGE_ALERT`):** posible saturación sostenida (`soil_moisture_pct >= 90%`) para revisar el drenaje
  de los camellones.

Los límites de temperatura y humedad relativa de `URGENT_IRRIGATION` salen de Hass. Para Lorena y Criollo no hay
fuente de demanda evaporativa extrema (secciones 2.2 y 2.3) [SIN FUENTE - POR VALIDAR EN CAMPO].

---

## 6. Pendientes de validación en campo

1. Curva de calibración del YL-100 contra gravimetría o tensiometría en el suelo de cada finca.
2. Unificar los umbrales de riego del firmware (30 % / 85 %) y de las reglas de etiquetado (45 % / 90 %).
3. Contraste de la lluvia modelada de Open-Meteo con un pluviómetro de la finca.
4. Confirmar las páginas y valores marcados [POR CONFIRMAR].
5. Lorena y Criollo: medir en fincas de Santander la temperatura, la humedad relativa y la humedad del suelo con
   las que producen bien, para llenar las celdas [SIN FUENTE - POR VALIDAR EN CAMPO].
6. Criollo: registrar en `crops` de qué árbol o zona viene el material, porque un criollo puede ser antillano o un
   cruce entre razas (cap. I, p. 81) y los valores por raza podrían no aplicarle.
7. Lorena: probar si un déficit hídrico corto antes de la floración mejora la producción (Burbano Díaz, 2023)
   antes de dejar que el riego lo evite.

---

## 7. Vacíos de la literatura para Lorena y Criollo

Se buscó en AGROSAVIA, UPRA, Finagro, revistas colombianas con DOI y repositorios de universidades colombianas. Lo
que **no existe** en lo revisado:

- **Humedad del suelo** (ψm, θv o porcentaje de sensor) por variedad o por raza antillana: no hay ninguna cifra.
- **Humedad relativa:** solo hay descripciones («alta humedad relativa», «la más adaptada a alta humedad»), no
  rangos numéricos.
- **Calor:** no hay temperatura crítica publicada para Lorena ni para la raza antillana; en Casanare el fruto de
  Lorena se formó con 26-34 °C (Vargas-Martínez et al., 2025, p. 8).
- **Luz:** no hay PAR ni lux por raza ni por variedad.
- **pH:** solo el rango general de la especie.
- **Lluvia:** solo una referencia anual por raza (< 1.000 mm/año) que no coincide con las zonas reales de cultivo.
- **Zonificación:** la búsqueda en UPRA solo devolvió la zonificación de aptitud de Hass; no se encontró una para
  Lorena ni para el aguacate criollo en Santander [POR CONFIRMAR que no exista].
- **Criollo:** no es una variedad con descripción propia; los valores por raza le aplican solo si el material es
  antillano.

Estudios de Lorena revisados que no traen umbrales de riego: fenología en trópico bajo (Vargas-Martínez et al.,
2025), polinización en el piedemonte de Casanare (Rodríguez-Torres et al., 2025) e inducción floral con déficit
hídrico (Burbano Díaz, 2023). Las cifras que se usaban antes para Lorena y Criollo (`soil_moisture_pct` de
50 %, frío ≤ 10 °C, lluvia de 18 mm, entre otras) no tenían fuente y no se recuperan.

---

## 8. Referencias

1. **Allen, R. G., Pereira, L. S., Raes, D., & Smith, M. (1998).** *Crop evapotranspiration: Guidelines for
   computing crop water requirements*. FAO Irrigation and Drainage Paper No. 56. FAO, Rome, Italy. 300 p.
   ISBN 92-5-104219-5. https://www.fao.org/3/x0490e/x0490e00.htm
2. **Amaya Corena, L. A., & Becerra Vanegas, L. A. (2014).** *Factibilidad para la creación de un jardín clonal de
   aguacate en el municipio de San Vicente de Chucurí - Santander* [Trabajo de grado, Producción Agroindustrial].
   Universidad Industrial de Santander. https://noesis.uis.edu.co/handle/20.500.14071/31578
3. **Bernal Estrada, J. A., & Díaz Díez, C. A. (Compiladores). (2020).** *Actualización tecnológica y buenas
   prácticas agrícolas (BPA) en el cultivo de aguacate* (2.ª ed.). AGROSAVIA, Mosquera, Colombia.
   DOI: https://doi.org/10.21930/agrosavia.manual.7403831
   * **Capítulo I:** Bernal Estrada, J. A., & Díaz Díez, C. A. *Generalidades del cultivo*, pp. 77-328.
   * **Capítulo II:** Díaz Díez, C. A., Bernal Estrada, J. A., & Tamayo Vélez, Á. *Ecofisiología del aguacate
     cv. Hass en el trópico andino colombiano*, pp. 331-377.
   * **Capítulo III:** Vásquez Gallo, L. A. *Buenas prácticas agrícolas (BPA)*, pp. 379-408.
   * **Capítulo IV:** Tamayo Vélez, Á., & Osorio Vega, N. W. *Nutrición y fertilización*, pp. 411-465.
4. **Burbano Díaz, R. A. (2023).** *Inducción floral de aguacate (Persea americana Mill.) var. Lorena y su
   relación con el contenido de agua en el suelo, en Palmira, Valle del Cauca, Colombia* [Tesis de maestría].
   Universidad Nacional de Colombia, sede Palmira. https://repositorio.unal.edu.co/handle/unal/84465
   (texto completo de acceso restringido; se cita el resumen).
5. **Cañas-Gutiérrez, G. P., Sepúlveda-Ortega, S., López-Hernández, F., Navas-Arboleda, A. A., & Cortés, A. J.
   (2022).** Inheritance of yield components and morphological traits in avocado cv. Hass from "Criollo" elite
   trees via half-sib seedling rootstocks. *Frontiers in Plant Science*, 13, 843099.
   DOI: https://doi.org/10.3389/fpls.2022.843099
6. **Dorado Guerra, D. Y., Grajales Guzmán, L. C., & Rebolledo Roa, A. (2017).** *Requerimientos hídricos del
   cultivo de aguacate (Persea americana) variedad Hass en zonas productoras de Colombia*. Corpoica (hoy
   AGROSAVIA), Mosquera, Colombia. 90 p. DOI: https://doi.org/10.21930/agrosavia.manual.7402322
7. **Ferreyra, R., & Sellés, G. (Eds.). (2007).** *Manejo del riego y suelo en palto*. Boletín INIA N° 160.
   INIA, Centro Regional de Investigación La Cruz, Chile. https://biblioteca.inia.cl/handle/20.500.14001/7099
8. **Ferreyra, R., Sellés, G., Gil, P., & Ruiz, R. (2011).** *Asfixia radicular en huertos de palto: Manejo del
   riego y suelo*. Boletín INIA N° 231. INIA, Centro Regional de Investigación La Cruz, Chile.
   https://biblioteca.inia.cl/handle/20.500.14001/7429
9. **Fondo para el Financiamiento del Sector Agropecuario (Finagro). (2020).** *Marco de Referencia
   Agroeconómico: aguacate criollo. Santander, municipio de San Vicente de Chucurí* (actualización de octubre de
   2020). 6 p. https://finagro.com.co/sites/default/files/2024-06/aguacate_criollo_santander.pdf
10. **Food and Agriculture Organization of the United Nations (FAO). (2023).** *Ripe for change: adapting avocado
    production to a changing climate*. Sustainable Tropical Fruits, No. 4. FAO, Rome, Italy. 6 p.
    DOI: https://doi.org/10.4060/cc7119en
11. **Instituto de Hidrología, Meteorología y Estudios Ambientales (IDEAM). (2018).** *Atlas Climatológico de
    Colombia*. Bogotá, Colombia. http://atlas.ideam.gov.co/visorAtlasClimatologico.html
12. **Rebolledo-Roa, A., Dorado-Guerra, D. Y., Grajales-Guzmán, L. C., Trejos-Arana, A. M., & Rodríguez-León,
    A. K. (2023).** *Criterios para la definición de planes de fertilización y la aplicación de riego en cultivos
    de aguacate Hass con un enfoque tecnificado*. AGROSAVIA, Mosquera, Colombia. 328 p. ISBN e-book
    978-958-740-680-1. DOI: https://doi.org/10.21930/agrosavia.analisis.7406801
13. **Rodríguez-Torres, R., Solarte-Cabrera, V. M., Arias-Barrera, E., Mora-Vega, H. A., Porcel, M., &
    Miranda-Lasprilla, D. (2025).** Complementarity between *Apis mellifera* and wild pollinators in 'Lorena'
    avocado fruit set in the Colombian Llanos foothills. *Revista Colombiana de Ciencias Hortícolas*, 19(2), 1-13.
    DOI: https://doi.org/10.19053/uptc.24223719.20786
14. **Schaffer, B., Gil, P. M., Mickelbart, M. V., & Whiley, A. W. (2013).** Ecophysiology. En: Schaffer, B.,
    Wolstenholme, B. N., & Whiley, A. W. (Eds.), *The Avocado: Botany, Production and Uses* (2.ª ed.,
    pp. 168-199). CAB International, Wallingford, UK. DOI: https://doi.org/10.1079/9781845937010.0168
15. **Silber, A., Israeli, Y., Levi, M., Keinan, A., Shapira, O., Chudi, G., Golan, A., Noy, M., Levkovitch, I.,
    & Assouline, S. (2012).** Response of 'Hass' avocado trees to irrigation management and root constraint.
    *Agricultural Water Management*, 104, 95-103. DOI: https://doi.org/10.1016/j.agwat.2011.12.003
16. **Vargas-Martínez, E. G., Miranda-Lasprilla, D., Molano-Avellaneda, Z. P., Alzate-Calixto, J., &
    Botero-Benavides, J. (2025).** Phenological characterization of the 'Lorena' avocado under lowland tropical
    conditions. *Revista Colombiana de Ciencias Hortícolas*, 19(1), 1-12.
    DOI: https://doi.org/10.19053/uptc.24223719.20590
