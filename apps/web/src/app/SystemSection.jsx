import { NavLink, Outlet } from 'react-router';

import { Icon } from '@/components/ui/Icon';
import { getSession } from '@/lib/auth/session';

import { systemItemsFor } from './navigation';

/**
 * Marco de las pantallas de Sistema: subpestañas para pasar entre las secciones que el usuario
 * puede usar (todas el administrador; las de mantenimiento el técnico) y la elegida debajo.
 */
export function SystemSection() {
  return (
    <>
      <nav className="section-tabs" aria-label="Sistema">
        {systemItemsFor(getSession()?.user).map((item) => (
          <NavLink key={item.to} to={item.to} className="section-tabs__link">
            <Icon name={item.icon} size={16} />
            {item.label}
          </NavLink>
        ))}
      </nav>
      <Outlet />
    </>
  );
}
