import { Icon } from '@/components/ui/Icon';

/**
 * Carta en miniatura de «Páginas de trabajo»: la captura de la página reducida, su ícono y
 * su nombre.
 *
 * @param {{ feature: (typeof import('../content').PLATFORM_FEATURES)[number] }} props
 */
export function PageCard({ feature }) {
  return (
    <span className="page-card">
      <span className="page-card__thumb" aria-hidden="true">
        <img src={feature.image} width="1200" height="750" loading="lazy" decoding="async" alt="" />
      </span>
      <span className="page-card__text">
        <Icon name={feature.icon} size={18} />
        <strong>{feature.title}</strong>
      </span>
    </span>
  );
}
