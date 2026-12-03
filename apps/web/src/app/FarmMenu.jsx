import { Link } from 'react-router';

import { Icon } from '@/components/ui/Icon';
import { useCurrentFarm } from '@/hooks/useCurrentFarm';

import { FarmSwitcher } from './FarmSwitcher';
import { newFarmLink, USERS_PATH } from './routes';

/**
 * La finca que se ve, siempre a la vista en la barra superior y en todos los tamaños. En las
 * pruebas del 23/11 no se encontraba cómo cambiar de finca ni cómo crear una: el cambio estaba
 * dentro del menú de la cuenta y el nombre solo se veía en pantallas anchas. Abre un menú con
 * las demás fincas y, para el administrador, «Agregar finca» y «Asignar fincas a
 * agricultores». Quien ve una sola finca y no administra solo ve su nombre.
 *
 * @param {{ isAdmin: boolean }} props
 */
export function FarmMenu({ isAdmin }) {
  const { farm, farms } = useCurrentFarm();
  const name = farm?.name ?? 'Sin finca';

  if (!isAdmin && farms.length < 2) {
    if (!farm) return null;
    return (
      <p className="farm-menu farm-menu--static">
        <Icon name="trees" size={16} />
        <span className="farm-menu__text">
          <span className="farm-menu__label">Finca</span>
          <span className="farm-menu__name">{name}</span>
        </span>
      </p>
    );
  }

  return (
    <details className="menu farm-menu">
      <summary className="menu__trigger farm-menu__trigger" aria-label={`Finca: ${name}. Cambiar`}>
        <Icon name="trees" size={16} />
        <span className="farm-menu__text">
          <span className="farm-menu__label">Finca</span>
          <span className="farm-menu__name">{name}</span>
        </span>
        <Icon name="chevronDown" size={16} />
      </summary>
      <div className="menu__panel farm-menu__panel">
        <FarmSwitcher />
        {isAdmin && (
          <>
            <Link {...newFarmLink} className="menu__item">
              <Icon name="plus" size={16} /> Agregar finca
            </Link>
            <Link to={USERS_PATH} className="menu__item">
              <Icon name="users" size={16} /> Asignar fincas a agricultores
            </Link>
          </>
        )}
      </div>
    </details>
  );
}
