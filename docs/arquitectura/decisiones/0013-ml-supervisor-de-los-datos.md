# 0013 · El ML valida y prioriza los datos; las reglas fijas protegen

**Estado:** propuesta · 2026-11-22 · amplía `services/inference` y el dominio `alerts`; no cambia `contracts/`

## Contexto
Se pidió que el ML administre la información del proyecto y valide y corrobore las alertas: de desconexión de los nodos, del riego, de la calidad de la humedad y de todo lo importante. Hoy:

- **Las alertas son reglas fijas del core** (`domains/alerts/service.py`, `raise_due`):
  - nodo desconectado o más de 10 min sin datos;
  - riego fallido;
  - los umbrales por finca.
- **El ML solo recomienda el riego** (`irrigation-0.2.0`, [ADR 0010](0010-modelo-riego-balance-hidrico.md)), servido por `services/inference`.
- **Nadie revisa si una lectura es creíble**, solo si está vieja (más de 5 min).
- **No hay datos reales etiquetados** de fallas de sensores, de riego ni de conexión. Todo lo entrenado sale del simulador.

## Decisión
1. **El ML valida, explica y prioriza; no decide sobre la válvula ni reemplaza a las reglas.**
   - Las salvaguardas del riego (`AGENTS.md`) y las alertas de nodo caído siguen siendo reglas fijas: un modelo puede equivocarse y esas no pueden depender de él.
   - Sin datos reales, un modelo que solo avisa se puede probar en el piloto; uno que decide, no.
2. **Tareas, en este orden.** Cada una se entrena en `ml/src/avonitor_ml/tasks/<tarea>/` y se sirve en su endpoint de la inferencia, que sigue sin conocer la base de datos.
   1. **Calidad de la lectura:** sensor pegado, saltos imposibles, el YL-100 saturado o desenterrado, deriva frente a los otros nodos y al clima. Empieza con una base estadística por nodo; se evalúa inyectando fallas en el simulador.
   2. **Validación del riego:** comparar cuánto debió subir la humedad según el balance hídrico con cuánto subió. Detecta la válvula que no abrió, la manguera rota y la fuga.
   3. **Nodo en riesgo:** caída de la señal y huecos cada vez más seguidos, antes de que se caiga. La caída la sigue avisando la regla.
   4. **Confianza de la recomendación:** con datos que el modelo de riego nunca vio, o marcados dudosos por la tarea 1, no recomendar en automático.
   5. **Agrupar las alertas de una misma causa.**
3. **El core** arma la serie, llama a la inferencia y guarda el resultado con la versión del modelo. El dominio `alerts` crea la alerta con un `kind` nuevo (`anomaly`) cuando pasa el umbral, y guarda el porqué.
4. **La web** muestra quién la detectó («modelo `quality-0.1.0`, 82 %») y los datos en que se basó, con un botón **«¿Fue correcta?»**. Esa respuesta es la etiqueta real que hoy falta.
5. **En el piloto**, las alertas del modelo son «a revisar» y no disparan ninguna acción.

## Consecuencias
- **Base de datos:** migración para el `kind` nuevo y para guardar el puntaje, la versión del modelo y la respuesta de quien revisa.
- **Para pasar del piloto a producción** hay que fijar cuántas falsas alarmas por nodo y por día se toleran. **[POR CONFIRMAR]** con la coordinación y el productor.
- **Por decidir:**
  - si una lectura dudosa suspende el riego automático (pasa a manual) o solo avisa;
  - quién responde «¿Fue correcta?» y si su respuesta reentrena directo o pasa antes por una revisión;
  - si las alertas del modelo van en la misma bandeja, con su marca, o en Análisis.
- **Plagas y enfermedades** (fase 2) quedan fuera: necesitan otros sensores o imágenes y su propio ADR.
