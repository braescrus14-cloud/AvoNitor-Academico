import { useState } from 'react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { Icon } from '@/components/ui/Icon';
import { errorReason } from '@/lib/api/client';

import { useSetKit } from '../api';
import { countsOf, itemsOf, sameKit } from '../kit';

/**
 * Editor del kit de un nodo: una fila por componente del catálogo con un contador de 0 al
 * tope que fija el core. Guarda con `PUT /system/kits/{node_id}`; si el core lo rechaza, un
 * aviso dice su motivo.
 *
 * @param {{
 *   kit: { node_id: string, farm_id: string, items: { model: string, count: number }[] },
 *   catalog: { model: string, label: string, max_per_node: number }[],
 *   onDone: () => void,
 * }} props
 */
export function KitEditor({ kit, catalog, onDone }) {
  const stored = countsOf(kit.items);
  const [counts, setCounts] = useState(stored);
  const setKit = useSetKit();
  const items = itemsOf(counts, catalog);
  const unchanged = sameKit(stored, counts);

  const change = (model, delta, max) =>
    setCounts((current) => ({
      ...current,
      [model]: Math.min(max, Math.max(0, (current[model] ?? 0) + delta)),
    }));

  function save(event) {
    event.preventDefault();
    setKit.mutate(
      { nodeId: kit.node_id, farmId: kit.farm_id, items },
      {
        onSuccess: () => {
          toast.success(`Kit de ${kit.node_id} guardado`);
          onDone();
        },
        onError: (error) =>
          toast.error('No se pudo guardar el kit', { description: errorReason(error) }),
      },
    );
  }

  return (
    <form className="kit-editor" onSubmit={save}>
      <ul className="kit-editor__list">
        {catalog.map((component) => {
          const count = counts[component.model] ?? 0;
          return (
            <li key={component.model} className={count === 0 ? 'is-off' : undefined}>
              <span>
                <strong>{component.model}</strong>
                <span className="muted">{component.label}</span>
              </span>
              <span
                className="kit-stepper"
                role="group"
                aria-label={`Unidades de ${component.model}`}
              >
                <button
                  type="button"
                  className="icon-button"
                  onClick={() => change(component.model, -1, component.max_per_node)}
                  disabled={count === 0}
                  aria-label={`Quitar un ${component.model}`}
                >
                  <Icon name="minus" size={16} />
                </button>
                <output className="tabular" aria-live="polite">
                  {count}
                </output>
                <button
                  type="button"
                  className="icon-button"
                  onClick={() => change(component.model, 1, component.max_per_node)}
                  disabled={count >= component.max_per_node}
                  aria-label={`Agregar un ${component.model}`}
                >
                  <Icon name="plus" size={16} />
                </button>
              </span>
            </li>
          );
        })}
      </ul>
      {items.length === 0 && <p className="muted">El nodo necesita al menos un sensor.</p>}
      <div className="kit-editor__actions">
        <Button variant="ghost" size="sm" onClick={onDone}>
          Cancelar
        </Button>
        <Button
          type="submit"
          size="sm"
          icon="check"
          disabled={unchanged || items.length === 0 || setKit.isPending}
        >
          {setKit.isPending ? 'Guardando…' : 'Guardar kit'}
        </Button>
      </div>
    </form>
  );
}
