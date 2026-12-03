import { motion } from 'motion/react';

/**
 * Interruptor accesible (`role="switch"`) que además escribe "Sí" o "No", para no depender
 * de la posición o el color del control.
 *
 * @param {{
 *   label: string,
 *   checked: boolean,
 *   onChange: (checked: boolean) => void,
 *   disabled?: boolean,
 * }} props
 */
export function Switch({ label, checked, onChange, disabled = false }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      className="switch"
      disabled={disabled}
      onClick={() => onChange(!checked)}
    >
      <span className="switch__track">
        <motion.span
          className="switch__thumb"
          layout
          transition={{ type: 'spring', stiffness: 600, damping: 34 }}
        />
      </span>
      <span className="switch__text">{checked ? 'Sí' : 'No'}</span>
    </button>
  );
}
