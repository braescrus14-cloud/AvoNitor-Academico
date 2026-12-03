import { useState } from 'react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { Field } from '@/components/ui/Field';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { errorReason } from '@/lib/api/client';
import { SOURCE_LABELS } from '@/lib/water';

import { useCreatePump, useUpdatePump } from '../api';
import { initialPumpValues, pumpFormErrors, pumpPayload } from '../pumpForm';

const SOURCE_OPTIONS = Object.entries(SOURCE_LABELS).map(([value, label]) => ({ value, label }));

/**
 * Alta o cambio de una bomba, solo para el administrador: nombre, fuente (pozo, tanque o red;
 * no se cambia después del alta), capacidad de la fuente, caudal y nodos que riega. Un nodo
 * que ya tenía bomba pasa a esta. La API rechaza lo que no cumple y el aviso dice por qué.
 *
 * @param {{
 *   pump?: object,
 *   nodeId?: string,
 *   nodes: { node_id: string, name: string }[],
 *   onDone: () => void,
 * }} props `pump` al cambiar una; sin ella es un alta que arranca con `nodeId`.
 */
export function PumpForm({ pump, nodeId, nodes, onDone }) {
  const isNew = !pump;
  const [values, setValues] = useState(() => initialPumpValues(pump, nodeId));
  const [touched, setTouched] = useState(false);
  const create = useCreatePump();
  const update = useUpdatePump(pump?.id);
  const mutation = isNew ? create : update;
  const errors = touched ? pumpFormErrors(values) : {};
  const set = (field) => (event) => setValues({ ...values, [field]: event.target.value });

  function toggleNode(id) {
    const nodeIds = values.nodeIds.includes(id)
      ? values.nodeIds.filter((item) => item !== id)
      : [...values.nodeIds, id];
    setValues({ ...values, nodeIds });
  }

  function submit(event) {
    event.preventDefault();
    setTouched(true);
    if (Object.keys(pumpFormErrors(values)).length > 0) return;
    mutation.mutate(pumpPayload(values, isNew), {
      onSuccess: (saved) => {
        toast.success(isNew ? 'Bomba dada de alta' : 'Bomba actualizada', {
          description: saved.name,
        });
        onDone();
      },
      onError: (error) =>
        toast.error('No se pudo guardar la bomba', { description: errorReason(error) }),
    });
  }

  return (
    <form className="pump-form" onSubmit={submit} noValidate>
      <Field label="Nombre" error={errors.name}>
        {(props) => (
          <input
            {...props}
            className="input"
            value={values.name}
            onChange={set('name')}
            maxLength={80}
            placeholder="Pozo principal"
          />
        )}
      </Field>
      {isNew ? (
        <div className="field">
          <span className="field__label">Fuente de agua</span>
          <SegmentedControl
            label="Fuente de agua"
            options={SOURCE_OPTIONS}
            value={values.sourceKind}
            onChange={(sourceKind) => setValues({ ...values, sourceKind })}
          />
        </div>
      ) : (
        <p className="muted">Fuente: {SOURCE_LABELS[values.sourceKind]} (no se cambia).</p>
      )}
      <div className="pump-form__pair">
        {values.sourceKind !== 'network' && (
          <Field
            label="Capacidad (L)"
            hint="Sin ella no se calcula cuánta agua queda."
            error={errors.capacityL}
          >
            {(props) => (
              <input
                {...props}
                className="input"
                type="number"
                inputMode="decimal"
                min="0"
                step="any"
                value={values.capacityL}
                onChange={set('capacityL')}
              />
            )}
          </Field>
        )}
        <Field label="Caudal (L/min)" hint="El de la placa de la bomba." error={errors.flowLpm}>
          {(props) => (
            <input
              {...props}
              className="input"
              type="number"
              inputMode="decimal"
              min="0"
              step="any"
              value={values.flowLpm}
              onChange={set('flowLpm')}
            />
          )}
        </Field>
      </div>
      <fieldset className="pump-form__nodes">
        <legend className="field__label">Nodos que riega</legend>
        {nodes.map((node) => (
          <label key={node.node_id}>
            <input
              type="checkbox"
              checked={values.nodeIds.includes(node.node_id)}
              onChange={() => toggleNode(node.node_id)}
            />
            {node.name}
          </label>
        ))}
        <p className="field__hint">Un nodo que ya tenía bomba pasa a esta.</p>
      </fieldset>
      <div className="pump-form__actions">
        <Button variant="ghost" onClick={onDone}>
          Cancelar
        </Button>
        <Button type="submit" icon="check" disabled={mutation.isPending}>
          {mutation.isPending ? 'Guardando…' : isNew ? 'Dar de alta' : 'Guardar cambios'}
        </Button>
      </div>
    </form>
  );
}
