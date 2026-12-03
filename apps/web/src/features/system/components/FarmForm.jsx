import { useState } from 'react';

import { changedFields } from '../editing';

import { Button } from '@/components/ui/Button';
import { parseDecimalInput } from '@/lib/format';

import { SetupField } from './SetupField';
import { PUBLIC_ID_HINT, decimalError, publicIdError } from './setupValues';

const EMPTY = { id: '', name: '', municipality: '', latitude: '', longitude: '' };

/** Valores del formulario a partir de una finca guardada, para editarla. */
const valuesOf = (farm) => ({
  id: farm.id,
  name: farm.name,
  municipality: farm.municipality,
  latitude: String(farm.latitude),
  longitude: String(farm.longitude),
});

/**
 * Alta o edición de una finca: identificador MQTT, nombre, municipio y coordenadas (el clima
 * se pide para ese punto). Con `farm` edita: el identificador queda fijo, porque sus nodos lo
 * tienen configurado, y solo se envía lo que cambió. Los rangos y los repetidos los revisa la
 * API.
 *
 * @param {{
 *   onCreate?: (farm: object, reset: () => void) => void,
 *   farm?: { id: string, name: string, municipality: string, latitude: number, longitude: number },
 *   onSave?: (changes: object) => void,
 *   onCancel?: () => void,
 *   isPending: boolean,
 * }} props `onCreate` para el alta; `farm`, `onSave` y `onCancel` para editar.
 */
export function FarmForm({ onCreate, farm, onSave, onCancel, isPending }) {
  const [values, setValues] = useState(farm ? valuesOf(farm) : EMPTY);
  const set = (key) => (value) => setValues((current) => ({ ...current, [key]: value }));
  const errors = {
    id: publicIdError(values.id),
    latitude: decimalError(values.latitude),
    longitude: decimalError(values.longitude),
  };
  const complete = Object.values(values).every((value) => value.trim() !== '');
  const parsed = {
    name: values.name.trim(),
    municipality: values.municipality.trim(),
    latitude: parseDecimalInput(values.latitude),
    longitude: parseDecimalInput(values.longitude),
  };
  const changes = farm ? changedFields(farm, parsed) : null;
  const valid =
    complete &&
    !Object.values(errors).some(Boolean) &&
    (!changes || Object.keys(changes).length > 0);

  function submit(event) {
    event.preventDefault();
    if (!valid) return;
    if (farm) {
      onSave(changes);
      return;
    }
    onCreate({ id: values.id, ...parsed }, () => setValues(EMPTY));
  }

  return (
    <form className="setup-form" onSubmit={submit}>
      {farm ? (
        <p className="muted setup-form__fixed">
          Identificador <strong>{farm.id}</strong>: no se cambia, sus nodos lo tienen configurado.
        </p>
      ) : (
        <SetupField
          label="Identificador"
          value={values.id}
          onChange={set('id')}
          placeholder="finca-norte"
          hint={PUBLIC_ID_HINT}
          error={errors.id}
        />
      )}
      <SetupField
        label="Nombre"
        value={values.name}
        onChange={set('name')}
        placeholder="Finca Norte"
      />
      <SetupField
        label="Municipio"
        value={values.municipality}
        onChange={set('municipality')}
        placeholder="Lebrija, Santander"
      />
      <div className="setup-form__pair">
        <SetupField
          label="Latitud"
          value={values.latitude}
          onChange={set('latitude')}
          inputMode="decimal"
          placeholder="7,1193"
          error={errors.latitude}
        />
        <SetupField
          label="Longitud"
          value={values.longitude}
          onChange={set('longitude')}
          inputMode="decimal"
          placeholder="-73,1227"
          error={errors.longitude}
        />
      </div>
      {farm ? (
        <div className="row">
          <Button type="submit" icon="check" disabled={!valid || isPending}>
            {isPending ? 'Guardando…' : 'Guardar cambios'}
          </Button>
          <Button variant="ghost" onClick={onCancel} disabled={isPending}>
            Cancelar
          </Button>
        </div>
      ) : (
        <Button type="submit" icon="plus" disabled={!valid || isPending}>
          {isPending ? 'Creando…' : 'Crear finca'}
        </Button>
      )}
    </form>
  );
}
