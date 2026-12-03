import { Icon } from '@/components/ui/Icon';
import { Sparkline } from '@/components/ui/Sparkline';
import { formatVariableValue } from '@/lib/variables';

/**
 * Carta en miniatura de «Qué mide»: el ícono y el color de la variable, su dato y, si es de
 * un sensor, la mini gráfica de las últimas lecturas.
 *
 * @param {{
 *   variable: typeof import('@/lib/variables').SOIL_PH,
 *   value?: number | boolean,
 *   series: (number | null)[],
 *   pulseKey?: string,
 * }} props
 */
export function VariableCard({ variable, value, series, pulseKey }) {
  return (
    <span className={`variable-card variable-card--${variable.tone}`}>
      <span className="variable-card__icon">
        <Icon name={variable.icon} size={20} />
      </span>
      <span className="variable-card__text">
        <strong>{variable.label}</strong>
        <small className="tabular">{formatVariableValue(variable, value) ?? variable.unit}</small>
      </span>
      {variable.manual ? (
        <span className="variable-card__tag">Manual</span>
      ) : (
        <span className="variable-card__spark">
          <Sparkline
            values={series}
            tone={variable.tone}
            pulseKey={pulseKey}
            height={28}
            label={`${variable.label}: últimas lecturas`}
          />
        </span>
      )}
    </span>
  );
}
