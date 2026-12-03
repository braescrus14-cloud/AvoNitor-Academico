import { Link } from 'react-router';

import { Icon } from '@/components/ui/Icon';
import { Logo } from '@/components/ui/Logo';
import { PRIVACY_PATH, TERMS_PATH } from '@/lib/legal';

import { ROADMAP, SECTION_LINKS } from '../content';
import { Reveal } from './Reveal';

/**
 * Cierre de la presentación: lo que viene después del riego, la entrada a la plataforma y
 * el pie con las secciones y el origen del proyecto.
 *
 * @param {{ entry: { to: string, label: string } }} props
 */
export function LandingFooter({ entry }) {
  return (
    <footer className="landing-footer">
      <Reveal className="landing-closing">
        <span className="landing-closing__eyebrow">Hoy, el riego · Después, la sanidad</span>
        <h2>Los datos de hoy son la base de lo que detectará mañana.</h2>
        <ul className="landing-roadmap" aria-label="Lo que viene">
          {ROADMAP.map((item) => (
            <li key={item.label}>
              <Icon name={item.icon} size={18} />
              {item.label}
              <small>Próximamente</small>
            </li>
          ))}
        </ul>
        <Link to={entry.to} className="button button--lg landing-cta">
          {entry.longLabel} <Icon name="arrowRight" size={20} />
        </Link>
      </Reveal>

      <div className="landing-footer__base">
        <div className="landing-footer__brand">
          <Logo size={44} />
          <p>Monitoreo inteligente de cultivos de aguacate.</p>
        </div>
        <nav className="landing-footer__links" aria-label="Secciones de la presentación">
          {SECTION_LINKS.map((link) => (
            <a key={link.href} href={link.href}>
              {link.label}
            </a>
          ))}
          <Link to={entry.to}>{entry.label}</Link>
        </nav>
        <nav className="landing-footer__links" aria-label="Documentos legales">
          <Link to={PRIVACY_PATH}>Tratamiento de datos</Link>
          <Link to={TERMS_PATH}>Términos y condiciones</Link>
        </nav>
        <p className="landing-footer__origin">
          Equipo de Desarrollo de AvoNitor · CIAI · Unidades Tecnológicas de Santander
        </p>
      </div>
    </footer>
  );
}
