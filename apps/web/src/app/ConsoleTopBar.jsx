import { motion } from 'motion/react';
import { useEffect, useRef } from 'react';
import { Link, NavLink, useLocation } from 'react-router';

import { Icon } from '@/components/ui/Icon';
import { LiveIndicator } from '@/components/ui/LiveIndicator';
import { Logo } from '@/components/ui/Logo';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { useConsole } from '@/hooks/useConsole';
import { useNow } from '@/hooks/useNow';
import { getRange } from '@/lib/timeline';

import { FarmMenu } from './FarmMenu';
import { MAIN_TABS, SYSTEM_TAB } from './navigation';

const dateFormat = new Intl.DateTimeFormat('es-CO', { day: 'numeric', month: 'short' });

/**
 * Barra superior: marca, la finca que se ve (con su menú para cambiarla o agregar otra),
 * ventana de tiempo de la consola (solo en «Finca»), pestañas con contadores (y Sistema si el
 * usuario la puede usar), estado en vivo y usuario, con el modo claro u oscuro. En celular se
 * reduce a marca, finca, estado, alertas y el avatar, que abre el menú completo
 * (`onOpenMenu`); la navegación va abajo. En tableta las
 * pestañas muestran solo el ícono y su nombre queda para lectores de pantalla y como texto
 * emergente.
 *
 * @param {{
 *   counts: { online: string, valves: number, alerts: number },
 *   live: { updatedAt: number, isError: boolean },
 *   user?: { name: string },
 *   role: { label: string, icon: string },
 *   isAdmin: boolean,
 *   showSystem: boolean,
 *   showRange: boolean,
 *   onLogout: () => void,
 *   onShowGuide: () => void,
 *   onOpenMenu: () => void,
 * }} props `onShowGuide` vuelve a abrir la guía de primer uso.
 */
export function ConsoleTopBar({
  counts,
  live,
  user,
  role,
  isAdmin,
  showSystem,
  showRange,
  onLogout,
  onShowGuide,
  onOpenMenu,
}) {
  const { timeline } = useConsole();
  const to = useNow();
  const { key: locationKey } = useLocation();
  const bar = useRef(null);

  // Los menús desplegables se cierran al navegar, también cuando el enlace lleva a la misma
  // pantalla (como «Agregar finca» estando ya en Fincas y nodos).
  useEffect(() => {
    bar.current?.querySelectorAll('details[open]').forEach((menu) => menu.removeAttribute('open'));
  }, [locationKey]);

  const from = to - getRange(timeline.range).ms;
  const tabs = showSystem ? [...MAIN_TABS, SYSTEM_TAB] : MAIN_TABS;

  return (
    <header ref={bar} className="topbar">
      <Link to="/" className="topbar__brand" aria-label="AvoNitor, ir a la finca">
        {/* En celular solo la A, para que quepa el nombre de la finca. */}
        <Logo size={34} className="topbar__logo-full" />
        <Logo size={34} showName={false} className="topbar__logo-icon" />
      </Link>
      <span className="topbar__divider" aria-hidden="true" />
      <p className="topbar__context">
        <span className="topbar__title">Centro de control</span>
      </p>
      <FarmMenu isAdmin={isAdmin} />
      {showRange && (
        <p className="topbar__range">
          <Icon name="calendar" size={14} />
          <span className="tabular">
            {dateFormat.format(from)} – {dateFormat.format(to)}
          </span>
        </p>
      )}

      <nav className="topbar__tabs" aria-label="Principal">
        {tabs.map((tab) => (
          <NavLink key={tab.to} to={tab.to} end={tab.end} className="topbar__tab" title={tab.label}>
            {({ isActive }) => (
              <>
                {isActive && (
                  <motion.span
                    layoutId="topbar-tab"
                    className="topbar__tab-active"
                    transition={{ type: 'spring', stiffness: 500, damping: 40 }}
                  />
                )}
                <Icon name={tab.icon} size={16} />
                <span className="topbar__tab-label">{tab.label}</span>
                {tab.count && counts[tab.count] ? (
                  <span
                    className={
                      tab.count === 'alerts' ? 'count-pill count-pill--alert' : 'count-pill'
                    }
                  >
                    {counts[tab.count]}
                  </span>
                ) : null}
              </>
            )}
          </NavLink>
        ))}
      </nav>

      <div className="topbar__end">
        <LiveIndicator updatedAt={live.updatedAt} isError={live.isError} compact />
        <Link to="/alertas" className="icon-button topbar__bell">
          <Icon name={counts.alerts ? 'bellRing' : 'bell'} size={20} />
          {counts.alerts > 0 && <span className="icon-button__badge">{counts.alerts}</span>}
          <span className="visually-hidden">Alertas, {counts.alerts} nuevas</span>
        </Link>
        <button
          type="button"
          className="topbar__menu-button"
          aria-haspopup="dialog"
          aria-label={`Menú de ${user?.name ?? 'usuario'}`}
          onClick={onOpenMenu}
        >
          <span className="avatar" aria-hidden="true">
            {user?.name?.[0] ?? '·'}
          </span>
        </button>
        <details className="menu menu--user">
          <summary className="menu__trigger" aria-label={`Cuenta de ${user?.name ?? 'usuario'}`}>
            <span className="avatar" aria-hidden="true">
              {user?.name?.[0] ?? '·'}
            </span>
          </summary>
          <div className="menu__panel">
            <p className="menu__user">
              <strong>{user?.name}</strong>
              <span className="muted">
                <Icon name={role.icon} size={14} /> {role.label}
              </span>
            </p>
            <ThemeToggle variant="menu" />
            <button
              type="button"
              className="menu__item"
              onClick={(event) => {
                event.currentTarget.closest('details')?.removeAttribute('open');
                onShowGuide();
              }}
            >
              <Icon name="info" size={16} /> Ver la guía
            </button>
            <button type="button" className="menu__item" onClick={onLogout}>
              <Icon name="logout" size={16} /> Cerrar sesión
            </button>
          </div>
        </details>
      </div>
    </header>
  );
}
