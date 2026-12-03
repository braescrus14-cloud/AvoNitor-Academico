import { useEffect, useState } from 'react';
import { Link } from 'react-router';

import { Icon } from '@/components/ui/Icon';
import { Logo } from '@/components/ui/Logo';
import { ThemeToggle } from '@/components/ui/ThemeToggle';

import { SECTION_LINKS } from '../content';

/** Desde cuántos píxeles de desplazamiento la barra se separa del contenido con un borde. */
const RAISED_AFTER_PX = 12;

/**
 * Barra superior de la presentación: marca, anclas a las secciones, el modo claro u oscuro
 * y la entrada a la plataforma. Al bajar por la página toma fondo y borde para no
 * confundirse con el texto.
 *
 * @param {{ entry: { to: string, label: string } }} props
 *   `entry` es «Ingresar» sin sesión o «Ir a mi finca» con ella.
 */
export function LandingHeader({ entry }) {
  const [raised, setRaised] = useState(() => window.scrollY > RAISED_AFTER_PX);

  useEffect(() => {
    const update = () => setRaised(window.scrollY > RAISED_AFTER_PX);
    window.addEventListener('scroll', update, { passive: true });
    return () => window.removeEventListener('scroll', update);
  }, []);

  return (
    <header className={raised ? 'landing-header is-raised' : 'landing-header'}>
      <div className="landing-header__inner">
        <Link to="/inicio" className="landing-header__brand">
          <Logo size={40} />
        </Link>
        <nav className="landing-header__links" aria-label="Secciones">
          {SECTION_LINKS.map((link) => (
            <a key={link.href} href={link.href}>
              {link.label}
            </a>
          ))}
        </nav>
        <ThemeToggle />
        <Link to={entry.to} className="button button--primary button--md">
          {entry.label} <Icon name="arrowRight" size={18} />
        </Link>
      </div>
    </header>
  );
}
