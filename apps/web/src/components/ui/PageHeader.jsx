/**
 * Encabezado de página: antetítulo opcional, título en la fuente de display, texto de
 * apoyo y un espacio para acciones o filtros que en escritorio se alinea a la derecha.
 *
 * @param {{
 *   title: string,
 *   eyebrow?: string,
 *   description?: import('react').ReactNode,
 *   children?: import('react').ReactNode,
 * }} props
 */
export function PageHeader({ title, eyebrow, description, children }) {
  return (
    <header className="page-header">
      <div className="page-header__text">
        {eyebrow && <span className="eyebrow">{eyebrow}</span>}
        <h1>{title}</h1>
        {description && <p className="page-header__description">{description}</p>}
      </div>
      {children && <div className="page-header__actions">{children}</div>}
    </header>
  );
}
