import { useId } from 'react';

/**
 * Etiqueta, control y mensajes de un campo de formulario. `children` recibe el `id` y los
 * atributos ARIA para conectarlos con el control (input, select o textarea).
 *
 * @param {{
 *   label: string,
 *   hint?: string,
 *   error?: string,
 *   children: (controlProps: object) => import('react').ReactNode,
 * }} props
 */
export function Field({ label, hint, error, children }) {
  const id = useId();
  const hintId = hint ? `${id}-hint` : undefined;
  const errorId = error ? `${id}-error` : undefined;
  const describedBy = [hintId, errorId].filter(Boolean).join(' ') || undefined;

  return (
    <div className="field">
      <label className="field__label" htmlFor={id}>
        {label}
      </label>
      {children({ id, 'aria-describedby': describedBy, 'aria-invalid': error ? true : undefined })}
      {hint && (
        <p id={hintId} className="field__hint">
          {hint}
        </p>
      )}
      {error && (
        <p id={errorId} className="field__error" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
