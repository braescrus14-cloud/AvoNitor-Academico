import { Icon } from '@/components/ui/Icon';

/**
 * Grupo de fichas de selección múltiple con tope («Qué ver», «Qué nodos»). Una ficha llena el
 * tope y las demás se deshabilitan hasta quitar una.
 *
 * @param {{
 *   label: string,
 *   hint?: string,
 *   options: { value: string, label: string, icon?: string, color?: string }[],
 *   selected: string[],
 *   max: number,
 *   onToggle: (value: string) => void,
 *   className?: string,
 * }} props `className` se suma a `chip-group`, para ubicar el grupo en su barra.
 */
export function ChipGroup({ label, hint, options, selected, max, onToggle, className }) {
  const full = selected.length >= max;
  return (
    <div className={className ? `chip-group ${className}` : 'chip-group'}>
      <span className="field__label">
        {label} <span className="muted">{hint}</span>
      </span>
      <div className="chip-group__chips" role="group" aria-label={label}>
        {options.map((option) => {
          const pressed = selected.includes(option.value);
          return (
            <button
              key={option.value}
              type="button"
              className="chip"
              aria-pressed={pressed}
              disabled={!pressed && full}
              style={option.color && pressed ? { '--chip-color': option.color } : undefined}
              onClick={() => onToggle(option.value)}
            >
              {option.icon && <Icon name={option.icon} size={14} />}
              {option.color && pressed && (
                <span
                  className="chip__swatch"
                  style={{ background: option.color }}
                  aria-hidden="true"
                />
              )}
              {option.label}
            </button>
          );
        })}
      </div>
    </div>
  );
}
