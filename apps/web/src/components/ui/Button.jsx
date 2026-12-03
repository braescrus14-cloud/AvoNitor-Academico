import { Icon } from './Icon';

/**
 * Botón de la guía visual: `primary` (una acción principal por bloque), `secondary`
 * (superficie con borde), `ghost` (acción discreta) y `danger` (acciones que detienen
 * algo). Alto mínimo de 48 px para usarlo con el pulgar en campo; `sm` solo para acciones
 * secundarias dentro de tarjetas.
 *
 * @param {{
 *   variant?: 'primary' | 'secondary' | 'ghost' | 'danger',
 *   size?: 'md' | 'sm' | 'lg',
 *   icon?: string,
 *   iconAfter?: string,
 *   block?: boolean,
 *   type?: 'button' | 'submit',
 * } & import('react').ButtonHTMLAttributes<HTMLButtonElement>} props
 */
export function Button({
  variant = 'primary',
  size = 'md',
  icon,
  iconAfter,
  block = false,
  type = 'button',
  className = '',
  children,
  ...rest
}) {
  const classes = [
    'button',
    `button--${variant}`,
    `button--${size}`,
    block && 'button--block',
    className,
  ]
    .filter(Boolean)
    .join(' ');
  return (
    <button type={type} className={classes} {...rest}>
      {icon && <Icon name={icon} size={size === 'lg' ? 22 : 18} />}
      {children}
      {iconAfter && <Icon name={iconAfter} size={18} />}
    </button>
  );
}
