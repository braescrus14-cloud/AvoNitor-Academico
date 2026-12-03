import { Field } from '@/components/ui/Field';

/**
 * Campo de texto de los formularios de alta (finca, lote y nodo).
 *
 * @param {{
 *   label: string,
 *   value: string,
 *   onChange: (value: string) => void,
 *   hint?: string,
 *   error?: string,
 *   placeholder?: string,
 *   inputMode?: string,
 * }} props
 */
export function SetupField({ label, value, onChange, hint, error, placeholder, inputMode }) {
  return (
    <Field label={label} hint={hint} error={error}>
      {(props) => (
        <input
          {...props}
          className="input"
          value={value}
          placeholder={placeholder}
          inputMode={inputMode}
          onChange={(event) => onChange(event.target.value)}
        />
      )}
    </Field>
  );
}
