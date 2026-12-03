import { Icon } from '@/components/ui/Icon';

const MIN_MINUTES = 1;

/**
 * Ajuste fino de la duración con botones grandes de − y +, más fácil con guantes o con una
 * mano que escribir en un campo numérico.
 *
 * @param {{ minutes: number, maxMinutes: number, onChange: (minutes: number) => void }} props
 */
export function DurationStepper({ minutes, maxMinutes, onChange }) {
  return (
    <div className="stepper" role="group" aria-label="Duración del riego">
      <button
        type="button"
        className="stepper__button"
        onClick={() => onChange(Math.max(MIN_MINUTES, minutes - 1))}
        disabled={minutes <= MIN_MINUTES}
      >
        <Icon name="minus" size={22} />
        <span className="visually-hidden">Un minuto menos</span>
      </button>
      <output className="stepper__value" aria-live="polite">
        <strong className="tabular">{minutes}</strong>
        <span>min · máx. {maxMinutes}</span>
      </output>
      <button
        type="button"
        className="stepper__button"
        onClick={() => onChange(Math.min(maxMinutes, minutes + 1))}
        disabled={minutes >= maxMinutes}
      >
        <Icon name="plus" size={22} />
        <span className="visually-hidden">Un minuto más</span>
      </button>
    </div>
  );
}
