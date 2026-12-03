import { AnimatePresence, motion, useReducedMotion } from 'motion/react';

import { useTheme } from '@/hooks/useTheme';
import { setTheme } from '@/lib/theme';

import { Icon } from './Icon';

/**
 * Botón de modo claro u oscuro. La paleta nueva crece desde el botón (`lib/theme.js`) y
 * el ícono gira del sol a la luna. Dice en texto a qué modo pasa.
 *
 * @param {{ variant?: 'icon' | 'menu', className?: string }} props `icon` es un botón
 *   suelto con solo el ícono; `menu`, una opción de un menú (`.menu__item`) con su texto.
 */
export function ThemeToggle({ variant = 'icon', className = '' }) {
  const theme = useTheme();
  const reduceMotion = useReducedMotion();
  const next = theme === 'dark' ? 'light' : 'dark';
  const label = next === 'dark' ? 'Cambiar a modo oscuro' : 'Cambiar a modo claro';
  const inMenu = variant === 'menu';

  function handleClick(event) {
    const box = event.currentTarget.getBoundingClientRect();
    setTheme(next, { x: box.left + box.width / 2, y: box.top + box.height / 2 });
  }

  return (
    <button
      type="button"
      className={`${inMenu ? 'menu__item' : 'theme-toggle'} ${className}`}
      onClick={handleClick}
      aria-label={inMenu ? undefined : label}
      title={inMenu ? undefined : label}
    >
      <AnimatePresence mode="wait" initial={false}>
        <motion.span
          key={theme}
          className="theme-toggle__icon"
          initial={reduceMotion ? false : { rotate: -90, scale: 0.4, opacity: 0 }}
          animate={{ rotate: 0, scale: 1, opacity: 1 }}
          exit={reduceMotion ? undefined : { rotate: 90, scale: 0.4, opacity: 0 }}
          transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}
        >
          <Icon name={theme === 'dark' ? 'moon' : 'sun'} size={inMenu ? 16 : 20} />
        </motion.span>
      </AnimatePresence>
      {inMenu && (next === 'dark' ? 'Modo oscuro' : 'Modo claro')}
    </button>
  );
}
