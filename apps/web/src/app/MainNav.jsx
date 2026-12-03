import { motion } from 'motion/react';
import { NavLink } from 'react-router';

import { Icon } from '@/components/ui/Icon';

import { BOTTOM_NAV_PATHS, NAV_SECTIONS } from './navigation';

const ALL_ITEMS = NAV_SECTIONS.flatMap((section) => section.items);
const BOTTOM_ITEMS = BOTTOM_NAV_PATHS.map((path) => ALL_ITEMS.find((item) => item.to === path));

/** Ítem de navegación con la marca activa que se desliza entre opciones. */
function NavItem({ item, variant, alertCount }) {
  return (
    <li>
      <NavLink to={item.to} end={item.end} className="nav__link">
        {({ isActive }) => (
          <>
            {isActive && (
              <motion.span
                layoutId={`nav-active-${variant}`}
                className="nav__active"
                transition={{ type: 'spring', stiffness: 500, damping: 40 }}
              />
            )}
            <span className="nav__icon">
              <Icon name={item.icon} size={22} strokeWidth={isActive ? 2.4 : 2} />
              {item.to === '/alertas' && alertCount > 0 && (
                <span className="nav__badge">{alertCount}</span>
              )}
            </span>
            <span className="nav__label nav__label--long">{item.label}</span>
            <span className="nav__label nav__label--short">{item.shortLabel ?? item.label}</span>
          </>
        )}
      </NavLink>
    </li>
  );
}

/**
 * Navegación del celular: barra flotante con las cinco pestañas principales. El resto de
 * destinos está en el menú del avatar (`MenuSheet`). En tableta y escritorio navegan las
 * pestañas de la barra superior.
 *
 * @param {{ alertCount?: number }} props
 */
export function MainNav({ alertCount = 0 }) {
  return (
    <nav className="nav nav--bottom" aria-label="Principal">
      <ul>
        {BOTTOM_ITEMS.map((item) => (
          <NavItem key={item.to} item={item} variant="bottom" alertCount={alertCount} />
        ))}
      </ul>
    </nav>
  );
}
