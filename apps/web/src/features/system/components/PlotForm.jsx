import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { parseDecimalInput } from '@/lib/format';

import { changedFields } from '../editing';

import { SetupField } from './SetupField';
import { decimalError } from './setupValues';

/** Texto del área guardada para el campo; vacío si el lote no la tiene. */
const areaText = (value) => (value === null || value === undefined ? '' : String(value));

/**
 * Alta o edición de un lote: nombre y, si se sabe, el área y la variedad (el modelo usa la
 * variedad). Con `plot` edita y solo envía lo que cambió; un área o una variedad vacías no se
 * envían, porque la API no las borra con un null.
 *
 * @param {{
 *   onCreate?: (plot: object) => void,
 *   plot?: { name: string, area_ha: number | null, variety: string | null },
 *   onSave?: (changes: object) => void,
 *   onCancel: () => void,
 *   isPending: boolean,
 * }} props `onCreate` para el alta; `plot` y `onSave` para editar.
 */
export function PlotForm({ onCreate, plot, onSave, onCancel, isPending }) {
  const [name, setName] = useState(plot?.name ?? '');
  const [area, setArea] = useState(areaText(plot?.area_ha));
  const [variety, setVariety] = useState(plot?.variety ?? '');
  const areaError = decimalError(area);
  const parsed = {
    name: name.trim(),
    area_ha: parseDecimalInput(area),
    variety: variety.trim() || null,
  };
  const changes = plot
    ? Object.fromEntries(
        Object.entries(
          changedFields(
            { name: plot.name, area_ha: plot.area_ha ?? null, variety: plot.variety ?? null },
            parsed,
          ),
        ).filter(([, value]) => value !== null),
      )
    : null;
  const valid = parsed.name !== '' && !areaError && (!changes || Object.keys(changes).length > 0);

  function submit(event) {
    event.preventDefault();
    if (!valid) return;
    if (plot) {
      onSave(changes);
      return;
    }
    onCreate(parsed);
  }

  return (
    <form className="setup-form setup-form--inline" onSubmit={submit}>
      <SetupField label="Nombre del lote" value={name} onChange={setName} placeholder="Lote sur" />
      <div className="setup-form__pair">
        <SetupField
          label="Área (ha), opcional"
          value={area}
          onChange={setArea}
          inputMode="decimal"
          error={areaError}
        />
        <SetupField
          label="Variedad, opcional"
          value={variety}
          onChange={setVariety}
          placeholder="Hass"
        />
      </div>
      {plot?.variety && (
        <p className="muted setup-form__fixed">
          Otra variedad se guarda como resiembra: la de ahora queda en el historial del lote.
        </p>
      )}
      <div className="row setup-form__actions">
        <Button variant="ghost" onClick={onCancel} disabled={isPending}>
          Cancelar
        </Button>
        <Button type="submit" disabled={!valid || isPending}>
          {isPending ? 'Guardando…' : plot ? 'Guardar cambios' : 'Agregar lote'}
        </Button>
      </div>
    </form>
  );
}
