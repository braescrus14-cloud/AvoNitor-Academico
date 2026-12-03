import { Icon } from './Icon';

/**
 * Etiqueta de estado con ícono y texto: la guía prohíbe comunicar un estado solo con
 * color, así que `children` (el texto) es obligatorio. `pulse` agrega un punto que late,
 * reservado para estados "en vivo" (nodo en línea, válvula abierta).
 *
 * @param {{
 *   tone?: 'ok' | 'off' | 'info' | 'warning' | 'danger',
 *   icon?: string,
 *   pulse?: boolean,
 *   children: import('react').ReactNode,
 * }} props
 */
export function StatusBadge({ tone = 'off', icon, pulse = false, children }) {
  return (
    <span className={`badge badge--${tone}`}>
      {pulse && <span className="badge__pulse" aria-hidden="true" />}
      {icon && <Icon name={icon} size={14} strokeWidth={2.4} />}
      {children}
    </span>
  );
}
