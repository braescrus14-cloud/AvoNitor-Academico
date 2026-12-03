/**
 * Superficie de contenido. `variant` cambia el peso visual: `default` (blanca con borde),
 * `soft` (fondo verde suave, para información de apoyo) y `hero` (verde noche, para el
 * dato principal de una pantalla). `tone` agrega una franja izquierda de estado.
 *
 * @param {{
 *   title?: import('react').ReactNode,
 *   eyebrow?: string,
 *   action?: import('react').ReactNode,
 *   tone?: 'ok' | 'info' | 'warning' | 'danger',
 *   variant?: 'default' | 'soft' | 'hero',
 *   as?: string,
 *   className?: string,
 *   children?: import('react').ReactNode,
 * }} props
 */
export function Card({
  title,
  eyebrow,
  action,
  tone,
  variant = 'default',
  as: Tag = 'section',
  className = '',
  children,
}) {
  const classes = ['card', `card--${variant}`, tone && `card--${tone}`, className]
    .filter(Boolean)
    .join(' ');
  return (
    <Tag className={classes}>
      {(title || action || eyebrow) && (
        <header className="card__header">
          <div className="card__heading">
            {eyebrow && <span className="eyebrow">{eyebrow}</span>}
            {title && <h2 className="card__title">{title}</h2>}
          </div>
          {action}
        </header>
      )}
      {children}
    </Tag>
  );
}
