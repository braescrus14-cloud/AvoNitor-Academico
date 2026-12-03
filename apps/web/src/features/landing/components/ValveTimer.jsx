import { Icon } from '@/components/ui/Icon';

/** Radio del aro del temporizador dibujado (en unidades del SVG de 120 × 120). */
const TIMER_RADIUS = 50;
const TIMER_LENGTH = 2 * Math.PI * TIMER_RADIUS;

/**
 * Aro que se vacía y vuelve a llenarse: dibuja la idea de que toda orden de riego tiene un
 * tiempo máximo y la válvula se cierra al terminarlo. Reemplaza el banco de prueba de
 * «Riego seguro» mientras carga. Es decorativo.
 */
export function ValveTimer() {
  return (
    <div className="valve-timer" aria-hidden="true">
      <svg viewBox="0 0 120 120">
        <circle className="valve-timer__track" cx="60" cy="60" r={TIMER_RADIUS} />
        <circle
          className="valve-timer__ring"
          cx="60"
          cy="60"
          r={TIMER_RADIUS}
          style={{ '--timer-length': TIMER_LENGTH }}
        />
      </svg>
      <span className="valve-timer__center">
        <Icon name="valve" size={28} />
        <small>Se cierra sola</small>
      </span>
    </div>
  );
}
