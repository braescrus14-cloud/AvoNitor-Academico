import { formatNumber } from '@/lib/format';
import { SENSOR_VARIABLES, formatVariableValue } from '@/lib/variables';

/**
 * Las variables exactas con que el modelo decidió una ejecución: las del nodo y las dos del
 * clima. Así se entiende por qué recomendó lo que recomendó.
 *
 * @param {{ inputs: object }} props `inputs` de un elemento de `GET /analysis/runs`.
 */
export function RunInputs({ inputs }) {
  return (
    <dl className="run-inputs">
      {SENSOR_VARIABLES.map((variable) => (
        <div key={variable.key} style={{ '--input-color': `var(--var-${variable.tone})` }}>
          <dt>{variable.shortLabel}</dt>
          <dd className="tabular">{formatVariableValue(variable, inputs[variable.key]) ?? '—'}</dd>
        </div>
      ))}
      <div style={{ '--input-color': 'var(--var-humidity)' }}>
        <dt>Lluvia 24 h</dt>
        <dd className="tabular">{formatNumber(inputs.precipitation_mm, 1) ?? '—'} mm</dd>
      </div>
      <div style={{ '--input-color': 'var(--var-humidity)' }}>
        <dt>Prob. lluvia 12 h</dt>
        <dd className="tabular">{formatNumber(inputs.precipitation_probability_pct) ?? '—'} %</dd>
      </div>
    </dl>
  );
}
