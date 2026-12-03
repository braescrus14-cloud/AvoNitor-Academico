import { Icon } from '@/components/ui/Icon';
import { STAGE_LAYERS } from '@/lib/stageLayers';

/**
 * Capas del mapa 3D, como en un visor de terreno: cada una se prende o se apaga, y las que
 * lo permiten tienen su opacidad. El estado vive en la consola, así que se conserva al
 * cambiar de pestaña.
 *
 * @param {{
 *   layers: Record<string, { on: boolean, opacity: number }>,
 *   onToggle: (key: string) => void,
 *   onOpacity: (key: string, opacity: number) => void,
 * }} props
 */
export function LayerList({ layers, onToggle, onOpacity }) {
  return (
    <ul className="layer-list">
      {STAGE_LAYERS.map((layer) => {
        const state = layers[layer.key];
        return (
          <li key={layer.key} className={state.on ? 'layer-list__item is-on' : 'layer-list__item'}>
            <label className="layer-list__toggle">
              <input type="checkbox" checked={state.on} onChange={() => onToggle(layer.key)} />
              <Icon name={layer.icon} size={16} />
              <span>{layer.label}</span>
            </label>
            {layer.opacity !== undefined && state.on && (
              <label className="layer-list__opacity">
                <span className="visually-hidden">Opacidad de {layer.label}</span>
                <input
                  type="range"
                  min="0.1"
                  max="1"
                  step="0.05"
                  value={state.opacity}
                  onChange={(event) => onOpacity(layer.key, Number(event.target.value))}
                />
                <span className="tabular">{Math.round(state.opacity * 100)} %</span>
              </label>
            )}
          </li>
        );
      })}
    </ul>
  );
}
