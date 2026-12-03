import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { SetupField } from '@/features/system/components/SetupField';
import { parseDecimalInput } from '@/lib/format';

const LIMITS = { latitude: 90, longitude: 180 };

const errorOf = (text, limit) => {
  const value = parseDecimalInput(text);
  if (value === null) return undefined;
  return Number.isNaN(value) || Math.abs(value) > limit
    ? `Un número entre -${limit} y ${limit}`
    : undefined;
};

/**
 * Agregar un punto escribiendo sus coordenadas: sirve en el escritorio, sin GPS, con un punto
 * tomado de otro mapa o de un GPS de mano. No lleva precisión.
 *
 * @param {{ onAdd: (point: import('../capture').Sample) => void }} props
 */
export function ManualPoint({ onAdd }) {
  const [values, setValues] = useState({ latitude: '', longitude: '' });
  const errors = {
    latitude: errorOf(values.latitude, LIMITS.latitude),
    longitude: errorOf(values.longitude, LIMITS.longitude),
  };
  const lat = parseDecimalInput(values.latitude);
  const lon = parseDecimalInput(values.longitude);
  const valid = lat !== null && lon !== null && !errors.latitude && !errors.longitude;

  function submit(event) {
    event.preventDefault();
    if (!valid) return;
    onAdd({ lon, lat, accuracy_m: null });
    setValues({ latitude: '', longitude: '' });
  }

  return (
    <details className="manual-point">
      <summary>Escribir coordenadas</summary>
      <form className="manual-point__form" onSubmit={submit}>
        <SetupField
          label="Latitud"
          value={values.latitude}
          onChange={(latitude) => setValues((current) => ({ ...current, latitude }))}
          error={errors.latitude}
          placeholder="7,0811"
          inputMode="decimal"
        />
        <SetupField
          label="Longitud"
          value={values.longitude}
          onChange={(longitude) => setValues((current) => ({ ...current, longitude }))}
          error={errors.longitude}
          placeholder="-73,0498"
          inputMode="decimal"
        />
        <Button type="submit" variant="secondary" icon="plus" disabled={!valid}>
          Agregar punto
        </Button>
      </form>
    </details>
  );
}
