import { Icon } from './Icon';

/**
 * Mensaje para cuando no hay datos: ícono grande, frase que explica por qué y, si aplica,
 * qué hacer (`children`).
 *
 * @param {{ icon?: string, message: string, children?: import('react').ReactNode }} props
 */
export function EmptyState({ icon = 'leaf', message, children }) {
  return (
    <div className="empty-state">
      <span className="empty-state__icon">
        <Icon name={icon} size={28} />
      </span>
      <p>{message}</p>
      {children}
    </div>
  );
}
