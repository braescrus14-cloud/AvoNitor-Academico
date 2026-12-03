import { Icon } from '@/components/ui/Icon';

import { PlatformPreview } from './PlatformPreview';

/**
 * Carta grande de «Páginas de trabajo»: la captura real de la página dentro de una ventana
 * que se desplaza despacio, la muestra en vivo con su componente de la app encima y, al
 * lado, qué se hace en ella.
 *
 * @param {{
 *   feature: (typeof import('../content').PLATFORM_FEATURES)[number],
 *   preview: Omit<Parameters<typeof PlatformPreview>[0], 'kind'>,
 * }} props `preview` son los datos de la simulación para la muestra en vivo.
 */
export function PageStage({ feature, preview }) {
  return (
    <article className="page-stage">
      <div className="page-stage__window">
        <div className="page-stage__bar" aria-hidden="true">
          <span className="page-stage__dots">
            <i />
            <i />
            <i />
          </span>
          <span className="page-stage__url">avonitor · {feature.title}</span>
        </div>
        <div className="page-stage__shot">
          <img
            src={feature.image}
            width="1200"
            height="750"
            loading="lazy"
            decoding="async"
            alt={`Página «${feature.title}» de AvoNitor con la finca simulada.`}
          />
        </div>
        <div className="page-stage__live">
          <span className="page-stage__live-label">
            <i aria-hidden="true" /> En vivo
          </span>
          <PlatformPreview kind={feature.preview} {...preview} />
        </div>
      </div>

      <div className="page-stage__copy">
        <span className="page-stage__icon">
          <Icon name={feature.icon} size={24} />
        </span>
        <h3>{feature.title}</h3>
        <p>{feature.text}</p>
        <ul className="page-stage__list">
          {feature.highlights.map((highlight) => (
            <li key={highlight}>
              <Icon name="check" size={16} />
              {highlight}
            </li>
          ))}
        </ul>
      </div>
    </article>
  );
}
