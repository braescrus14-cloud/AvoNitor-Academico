/**
 * Bloque del panel lateral de la consola: título pequeño, acción opcional y contenido. Es
 * más denso que `Card`, como los paneles de una herramienta de análisis.
 *
 * @param {{
 *   title: import('react').ReactNode,
 *   meta?: import('react').ReactNode,
 *   action?: import('react').ReactNode,
 *   className?: string,
 *   children: import('react').ReactNode,
 * }} props `meta` va junto al título (p. ej. «6 de 8 en línea»).
 */
export function PanelSection({ title, meta, action, className = '', children }) {
  return (
    <section className={`panel-section ${className}`}>
      <header className="panel-section__head">
        <h3>{title}</h3>
        {meta && <span className="panel-section__meta">{meta}</span>}
        {action && <span className="panel-section__action">{action}</span>}
      </header>
      {children}
    </section>
  );
}
