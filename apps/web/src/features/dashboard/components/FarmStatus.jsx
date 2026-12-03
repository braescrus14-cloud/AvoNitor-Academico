import { Link } from 'react-router';

import { Icon } from '@/components/ui/Icon';

/**
 * Estado de la finca de un vistazo: una tarjeta por pregunta (¿algo falló?, ¿hay que regar?,
 * ¿llegan los datos?), con su tono, una frase y el enlace a la página donde se actúa. El
 * tono siempre va con texto e ícono, nunca solo con color.
 *
 * @param {{
 *   tiles: (import('@/lib/farmStatus').StatusTile & { key: string, label: string, to: string })[],
 * }} props
 */
export function FarmStatus({ tiles }) {
  return (
    <ul className="farm-status">
      {tiles.map((tile) => (
        <li key={tile.key}>
          <Link to={tile.to} className={`status-tile status-tile--${tile.tone}`}>
            <span className="status-tile__icon" aria-hidden="true">
              <Icon name={tile.icon} size={18} />
            </span>
            <span className="status-tile__text">
              <span className="status-tile__label">{tile.label}</span>
              <strong>{tile.title}</strong>
              <span className="status-tile__detail">{tile.detail}</span>
            </span>
            <Icon name="chevronRight" size={16} />
          </Link>
        </li>
      ))}
    </ul>
  );
}
