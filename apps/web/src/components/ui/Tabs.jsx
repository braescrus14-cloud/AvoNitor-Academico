import { motion } from 'motion/react';
import { useId } from 'react';

/**
 * Pestañas del panel lateral de la consola (Capas, Resumen, Clima…). La marca de la
 * pestaña activa se desliza; las flechas del teclado cambian de pestaña.
 *
 * @param {{
 *   label: string,
 *   tabs: { value: string, label: string, count?: number }[],
 *   value: string,
 *   onChange: (value: string) => void,
 * }} props `label` es el nombre accesible del grupo.
 */
export function Tabs({ label, tabs, value, onChange }) {
  const id = useId();

  function onKeyDown(event) {
    const index = tabs.findIndex((tab) => tab.value === value);
    const delta = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!delta) return;
    event.preventDefault();
    onChange(tabs[(index + delta + tabs.length) % tabs.length].value);
  }

  return (
    <div className="tabs" role="tablist" aria-label={label} onKeyDown={onKeyDown}>
      {tabs.map((tab) => {
        const active = tab.value === value;
        return (
          <button
            key={tab.value}
            type="button"
            role="tab"
            aria-selected={active}
            tabIndex={active ? 0 : -1}
            className={active ? 'tabs__tab is-active' : 'tabs__tab'}
            onClick={() => onChange(tab.value)}
          >
            {tab.label}
            {typeof tab.count === 'number' && <span className="count-pill">{tab.count}</span>}
            {active && <motion.span layoutId={`tabs-${id}`} className="tabs__bar" />}
          </button>
        );
      })}
    </div>
  );
}
