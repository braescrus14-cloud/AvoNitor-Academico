import { motion } from 'motion/react';
import { useId } from 'react';

import { Icon } from './Icon';

/**
 * Opciones de selección única como chips. La marca de la opción activa se desliza entre
 * ellas; en celular los chips envuelven en varias líneas en vez de desbordar la pantalla.
 *
 * @param {{
 *   label: string,
 *   options: { value: string, label: string, icon?: string, count?: number }[],
 *   value: string,
 *   onChange: (value: string) => void,
 * }} props `label` es el nombre accesible del grupo; `count` se muestra como contador.
 */
export function SegmentedControl({ label, options, value, onChange }) {
  const layoutId = useId();

  return (
    <div className="segmented" role="radiogroup" aria-label={label}>
      {options.map((option) => {
        const selected = option.value === value;
        return (
          <button
            key={option.value}
            type="button"
            role="radio"
            aria-checked={selected}
            className="segmented__option"
            onClick={() => onChange(option.value)}
          >
            {selected && (
              <motion.span
                layoutId={layoutId}
                className="segmented__pill"
                transition={{ type: 'spring', stiffness: 500, damping: 38 }}
              />
            )}
            <span className="segmented__content">
              {option.icon && <Icon name={option.icon} size={16} />}
              {option.label}
              {option.count !== undefined && (
                <span className="segmented__count">{option.count}</span>
              )}
            </span>
          </button>
        );
      })}
    </div>
  );
}
