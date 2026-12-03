import { useState } from 'react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { Field } from '@/components/ui/Field';
import { errorReason } from '@/lib/api/client';
import { toDateTimeLocalValue } from '@/lib/format';

import { useRecordHandWatering } from '../api';
import {
  HAND_MAX_LITERS,
  HAND_MAX_MINUTES,
  HAND_NOTES_MAX_LENGTH,
  handWateringPayload,
  validateHandWatering,
} from '../handWatering';

const emptyForm = () => ({
  wateredAt: toDateTimeLocalValue(new Date()),
  minutes: '',
  liters: '',
  notes: '',
});

/**
 * Formulario para anotar que se regó a mano (manguera o regadera) cerca del nodo. Así la
 * subida de la humedad no se toma por una falla del sensor y el modelo sabe que hubo agua.
 *
 * @param {{ nodeId: string, nodeName: string, onDone: () => void }} props
 */
export function HandWateringForm({ nodeId, nodeName, onDone }) {
  const record = useRecordHandWatering();
  const [form, setForm] = useState(emptyForm);
  const [errors, setErrors] = useState({});
  const change = (field) => (event) => setForm({ ...form, [field]: event.target.value });

  function handleSubmit(event) {
    event.preventDefault();
    const found = validateHandWatering(form, new Date());
    setErrors(found);
    if (Object.keys(found).length > 0) return;
    record.mutate(handWateringPayload(nodeId, form), {
      onSuccess: () => {
        toast.success('Riego a mano anotado', { description: `Ya aparece en ${nodeName}.` });
        onDone();
      },
    });
  }

  return (
    <form className="stack hand-watering-form" onSubmit={handleSubmit} noValidate>
      <p className="muted">
        ¿Regó con manguera o regadera cerca de {nodeName}? Anótelo para que el sistema sepa que la
        tierra se mojó por eso.
      </p>
      <Field label="¿Cuándo regó?" error={errors.wateredAt}>
        {(controlProps) => (
          <input
            {...controlProps}
            className="input"
            type="datetime-local"
            max={toDateTimeLocalValue(new Date())}
            value={form.wateredAt}
            onChange={change('wateredAt')}
          />
        )}
      </Field>
      <div className="hand-watering-form__row">
        <Field label="Minutos (opcional)" error={errors.minutes}>
          {(controlProps) => (
            <input
              {...controlProps}
              className="input"
              type="number"
              inputMode="numeric"
              min="1"
              max={HAND_MAX_MINUTES}
              step="1"
              placeholder="15"
              value={form.minutes}
              onChange={change('minutes')}
            />
          )}
        </Field>
        <Field label="Litros (opcional)" error={errors.liters}>
          {(controlProps) => (
            <input
              {...controlProps}
              className="input"
              type="number"
              inputMode="decimal"
              min="0"
              max={HAND_MAX_LITERS}
              step="any"
              placeholder="40"
              value={form.liters}
              onChange={change('liters')}
            />
          )}
        </Field>
      </div>
      <Field label="Nota (opcional)" error={errors.notes}>
        {(controlProps) => (
          <textarea
            {...controlProps}
            className="input"
            maxLength={HAND_NOTES_MAX_LENGTH}
            placeholder="Ej.: con manguera al pie del árbol"
            value={form.notes}
            onChange={change('notes')}
          />
        )}
      </Field>
      <div className="hand-watering-form__actions">
        <Button type="submit" icon="check" disabled={record.isPending}>
          {record.isPending ? 'Guardando…' : 'Guardar riego'}
        </Button>
        <Button type="button" variant="ghost" onClick={onDone}>
          Cancelar
        </Button>
      </div>
      {record.isError && (
        <p className="field__error" role="alert">
          No se pudo guardar. {errorReason(record.error)}
        </p>
      )}
    </form>
  );
}
