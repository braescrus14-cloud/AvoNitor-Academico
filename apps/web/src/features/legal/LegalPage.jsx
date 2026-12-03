import { Link } from 'react-router';

import { Icon } from '@/components/ui/Icon';
import { Logo } from '@/components/ui/Logo';
import { LEGAL_VERSION, PRIVACY_PATH, TERMS_PATH } from '@/lib/legal';

import { PRIVACY_POLICY } from './privacyPolicy';
import { TERMS_OF_USE } from './termsOfUse';
import './legal.css';

const DOCUMENTS = {
  privacy: { content: PRIVACY_POLICY, other: { to: TERMS_PATH, label: 'Términos y condiciones' } },
  terms: {
    content: TERMS_OF_USE,
    other: { to: PRIVACY_PATH, label: 'Política de tratamiento de datos' },
  },
};

/**
 * Documento legal público (política de datos o términos de uso), con índice y enlace al
 * otro documento. Se abre sin sesión: debe poder leerse antes de entrar.
 *
 * @param {{ kind: 'privacy' | 'terms' }} props
 */
export function LegalPage({ kind }) {
  const { content, other } = DOCUMENTS[kind];
  return (
    <main className="legal">
      <header className="legal__header">
        <Link to="/inicio" aria-label="AvoNitor, ir a la presentación">
          <Logo size={36} />
        </Link>
        <Link to="/login" className="back-link">
          <Icon name="chevronLeft" size={18} /> Volver al inicio de sesión
        </Link>
      </header>

      <article className="legal__body">
        <span className="eyebrow">Legal</span>
        <h1>{content.title}</h1>
        <p className="muted">
          {content.summary} Versión {LEGAL_VERSION}.
        </p>

        <nav className="legal__toc" aria-label="En esta página">
          <ol>
            {content.sections.map((section) => (
              <li key={section.id}>
                <a href={`#${section.id}`}>{section.title}</a>
              </li>
            ))}
          </ol>
        </nav>

        {content.sections.map((section) => (
          <section key={section.id} id={section.id} aria-labelledby={`${section.id}-title`}>
            <h2 id={`${section.id}-title`}>{section.title}</h2>
            {section.body.map((block, index) =>
              Array.isArray(block) ? (
                <ul key={index}>
                  {block.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              ) : (
                <p key={index}>{block}</p>
              ),
            )}
          </section>
        ))}

        <p className="legal__other">
          Consulte también: <Link to={other.to}>{other.label}</Link>.
        </p>
      </article>
    </main>
  );
}
