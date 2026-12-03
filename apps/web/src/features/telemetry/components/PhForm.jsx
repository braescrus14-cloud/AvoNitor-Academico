import { useState } from 'react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Field } from '@/components/ui/Field';
import { NodeSelect } from '@/components/ui/NodeSelect';
import { formatNumber, toDateTimeLocalValue } from '@/lib/format';
import { errorReason } from '@/lib/api/client';

import { useCreatePhReading } from '../api';
import { PhScale } from './PhScale';

/** Escala de pH; la API vuelve a validar el rango (docs/diseno/datos-api.md). */
const PH_MIN = 0;
const PH_MAX = 14;
const NOTES_MAX_LENGTH = 200;

/**
 * Revisa el formulario antes de enviarlo para avisar sin esperar a la red. Solo comprueba
 * formato; si el pH es bueno o malo para el cultivo lo decide el core.
 */
function validate({ value, measuredAt, notes }) {
  const errors = {};
  const ph = Number(value);
  if (value === '' || Number.isNaN(ph) || ph < PH_MIN || ph > PH_MAX) {
    errors.value = `Escriba un pH entre ${PH_MIN} y ${PH_MAX}.`;
  }
  if (!measuredAt || new Date(measuredAt) > new Date()) {
    errors.measuredAt = 'La fecha no puede estar en el futuro.';
  }
  if (notes.length > NOTES_MAX_LENGTH) {
    errors.notes = `Máximo ${NOTES_MAX_LENGTH} caracteres.`;
  }
  return errors;
}

/**
 * Formulario de una medición manual de pH.
 *
 * @param {{ nodes: { node_id: string, name: string, lot: string }[] }} props
 */
export function PhForm({ nodes }) {
  const createReading = useCreatePhReading();
  const [nodeId, setNodeId] = useState(nodes[0].node_id);
  const [value, setValue] = useState('');
  const [measuredAt, setMeasuredAt] = useState(() => toDateTimeLocalValue(new Date()));
  const [notes, setNotes] = useState('');
  const [errors, setErrors] = useState({});

  function handleSubmit(event) {
    event.preventDefault();
    const found = validate({ value, measuredAt, notes });
    setErrors(found);
    if (Object.keys(found).length > 0) return;

    createReading.mutate(
      {
        node_id: nodeId,
        value: Math.round(Number(value) * 10) / 10,
        measured_at: new Date(measuredAt).toISOString(),
        notes: notes.trim() || null,
      },
      {
        onSuccess: (reading) => {
          setValue('');
          setNotes('');
          toast.success(`pH ${formatNumber(reading.value, 1)} guardado`, {
            description: 'Ya aparece en el histórico.',
          });
        },
      },
    );
  }

  const phValue = value === '' ? null : Number(value);
  const scaleValue = phValue !== null && phValue >= PH_MIN && phValue <= PH_MAX ? phValue : null;

  return (
    <Card eyebrow="Registro manual" title="Nueva medición">
      <form className="stack" onSubmit={handleSubmit} noValidate>
        <NodeSelect label="Nodo o lote" nodes={nodes} value={nodeId} onChange={setNodeId} />
        <Field label="pH del suelo" hint="Entre 0 y 14, con un decimal." error={errors.value}>
          {(controlProps) => (
            <input
              {...controlProps}
              className="input input--big"
              type="number"
              inputMode="decimal"
              placeholder="6,5"
              step="0.1"
              min={PH_MIN}
              max={PH_MAX}
              value={value}
              onChange={(event) => setValue(event.target.value)}
            />
          )}
        </Field>
        <PhScale value={scaleValue} />
        <Field label="Fecha y hora de la medición" error={errors.measuredAt}>
          {(controlProps) => (
            <input
              {...controlProps}
              className="input"
              type="datetime-local"
              max={toDateTimeLocalValue(new Date())}
              value={measuredAt}
              onChange={(event) => setMeasuredAt(event.target.value)}
            />
          )}
        </Field>
        <Field label="Notas (opcional)" error={errors.notes}>
          {(controlProps) => (
            <textarea
              {...controlProps}
              className="input"
              maxLength={NOTES_MAX_LENGTH}
              placeholder="Ej.: muestra a 20 cm de profundidad"
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
            />
          )}
        </Field>
        <Button type="submit" size="lg" icon="check" block disabled={createReading.isPending}>
          {createReading.isPending ? 'Guardando…' : 'Guardar medición'}
        </Button>
        {createReading.isError && (
          <p className="field__error" role="alert">
            No se pudo guardar. {errorReason(createReading.error)}
          </p>
        )}
      </form>
    </Card>
  );
}
