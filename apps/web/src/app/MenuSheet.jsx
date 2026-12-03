import { AnimatePresence, motion } from 'motion/react';
import { useEffect } from 'react';
import { NavLink } from 'react-router';

import { Icon } from '@/components/ui/Icon';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { ROLE_DISPLAY } from '@/lib/roles';

import { FarmSwitcher } from './FarmSwitcher';
import { sectionsFor } from './navigation';

/**
 * Menú completo del celular, que abre el avatar de la barra superior: el usuario con su rol,
 * la finca que ve, el modo claro u oscuro y todos los destinos agrupados por sección (también
 * los de la barra de abajo, para que el menú sea un mapa completo). Se cierra al elegir un
 * destino, al tocar fuera o con Escape.
 *
 * @param {{
 *   open: boolean,
 *   onClose: () => void,
 *   user?: { name: string, role: string },
 *   onLogout: () => void,
 *   onShowGuide: () => void,
 * }} props `onShowGuide` cierra el menú y vuelve a abrir la guía de primer uso.
 */
export function MenuSheet({ open, onClose, user, onLogout, onShowGuide }) {
  const role = ROLE_DISPLAY[user?.role] ?? ROLE_DISPLAY.farmer;
  const sections = sectionsFor(user);

  useEffect(() => {
    if (!open) return undefined;
    const closeOnEscape = (event) => event.key === 'Escape' && onClose();
    window.addEventListener('keydown', closeOnEscape);
    return () => window.removeEventListener('keydown', closeOnEscape);
  }, [open, onClose]);

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            className="sheet-backdrop"
            onClick={onClose}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
          />
          <motion.div
            className="sheet"
            role="dialog"
            aria-modal="true"
            aria-label="Menú"
            initial={{ y: '100%' }}
            animate={{ y: 0 }}
            exit={{ y: '100%' }}
            transition={{ type: 'spring', stiffness: 380, damping: 38 }}
          >
            <span className="sheet__handle" aria-hidden="true" />
            <div className="sheet__user">
              <span className="avatar" aria-hidden="true">
                {user?.name?.[0] ?? '·'}
              </span>
              <span>
                <strong>{user?.name}</strong>
                <span className="muted">
                  <Icon name={role.icon} size={14} /> {role.label}
                </span>
              </span>
              <button
                type="button"
                className="button button--secondary button--sm"
                onClick={onLogout}
              >
                <Icon name="logout" size={18} /> Salir
              </button>
            </div>
            <div className="sheet__settings">
              <FarmSwitcher />
              <ThemeToggle variant="menu" />
              <button type="button" className="menu__item" onClick={onShowGuide}>
                <Icon name="info" size={16} /> Ver la guía
              </button>
            </div>
            {sections.map((section) => (
              <div key={section.title} className="sheet__section">
                <p className="nav__section-title">{section.title}</p>
                <div className="sheet__grid">
                  {section.items.map((item) => (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.end}
                      className="sheet__item"
                      onClick={onClose}
                    >
                      <span className="sheet__icon">
                        <Icon name={item.icon} size={22} />
                      </span>
                      {item.shortLabel ?? item.label}
                    </NavLink>
                  ))}
                </div>
              </div>
            ))}
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
