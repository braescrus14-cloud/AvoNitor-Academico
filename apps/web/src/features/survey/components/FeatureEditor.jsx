import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { SetupField } from '@/features/system/components/SetupField';
import { parseDecimalInput } from '@/lib/format';

import { editablePoints, geometryOf, readyToSave } from '../capture';
import { kindOf } from '../kinds';

const LIMITS = { lat: 90, lon: 180 };

/** El número del campo, o `null` si está vacío o fuera del rango de la coordenada. */
function coordinateOf(text, limit) {
  const value = parseDecimalInput(text);
  return value === null || Number.isNaN(value) || Math.abs(value) > limit ? null : value;
}

/**
 * Corrige un elemento ya guardado, en el escritorio o en el celular: el nombre, la distancia
 * entre árboles de una hilera y cada punto (cambiar sus coordenadas, quitarlo o agregar uno).
 * El tipo y el lote no se cambian: se borra y se marca de nuevo. Solo envía lo que cambió; la
 * API valida la figura y vuelve a medir.
 *
 * @param {{
 *   feature: { kind: string, name: string | null, geometry: object, properties: object },
 *   onSave: (changes: object) => void,
 *   onCancel: () => void,
 *   onPreview: (points: import('../capture').Sample[]) => void,
 *   isPending: boolean,
 * }} props `onPreview` recibe los puntos válidos para dibujarlos en el plano.
 */
export function FeatureEditor({ feature, onSave, onCancel, onPreview, isPending }) {
  const kind = kindOf(feature.kind);
  const [name, setName] = useState(feature.name ?? '');
  const [spacing, setSpacing] = useState(
    feature.properties?.spacing_m == null ? '' : String(feature.properties.spacing_m),
  );
  const [rows, setRows] = useState(() =>
    editablePoints(feature.geometry).map((point) => ({
      lat: String(point.lat),
      lon: String(point.lon),
    })),
  );

  const points = rows.map((row) => ({
    lat: coordinateOf(row.lat, LIMITS.lat),
    lon: coordinateOf(row.lon, LIMITS.lon),
    accuracy_m: null,
  }));
  const allValid = points.every((point) => point.lat !== null && point.lon !== null);
  const spacingValue = parseDecimalInput(spacing);
  const spacingError =
    spacingValue !== null && (Number.isNaN(spacingValue) || spacingValue <= 0)
      ? 'Un número mayor que 0, en metros'
      : undefined;

  const geometry =
    allValid && readyToSave(kind.shape, points) ? geometryOf(kind.shape, points) : null;
  const changes = {};
  if (name.trim() && name.trim() !== (feature.name ?? '')) changes.name = name.trim();
  if (geometry && JSON.stringify(geometry) !== JSON.stringify(feature.geometry)) {
    changes.geometry = geometry;
  }
  if (kind.spacing && !spacingError && spacingValue !== (feature.properties?.spacing_m ?? null)) {
    const others = Object.fromEntries(
      Object.entries(feature.properties ?? {}).filter(([key]) => key !== 'spacing_m'),
    );
    changes.properties = spacingValue === null ? others : { ...others, spacing_m: spacingValue };
  }
  const valid = Boolean(geometry) && !spacingError && Object.keys(changes).length > 0;

  function changeRows(next) {
    setRows(next);
    onPreview(
      next
        .map((row) => ({
          lat: coordinateOf(row.lat, LIMITS.lat),
          lon: coordinateOf(row.lon, LIMITS.lon),
          accuracy_m: null,
        }))
        .filter((point) => point.lat !== null && point.lon !== null),
    );
  }

  const setCell = (index, key, value) =>
    changeRows(rows.map((row, i) => (i === index ? { ...row, [key]: value } : row)));

  function submit(event) {
    event.preventDefault();
    if (valid) onSave(changes);
  }

  return (
    <form className="feature-editor" onSubmit={submit}>
      <div className="feature-editor__fields">
        <SetupField label="Nombre" value={name} onChange={setName} />
        {kind.spacing && (
          <SetupField
            label="Entre árboles (m)"
            value={spacing}
            onChange={setSpacing}
            inputMode="decimal"
            error={spacingError}
          />
        )}
      </div>
      <ol className="feature-editor__points">
        {rows.map((row, index) => (
          <li key={index}>
            <span className="feature-editor__index">{index + 1}</span>
            <input
              className="input"
              aria-label={`Latitud del punto ${index + 1}`}
              inputMode="decimal"
              value={row.lat}
              aria-invalid={points[index].lat === null}
              onChange={(event) => setCell(index, 'lat', event.target.value)}
            />
            <input
              className="input"
              aria-label={`Longitud del punto ${index + 1}`}
              inputMode="decimal"
              value={row.lon}
              aria-invalid={points[index].lon === null}
              onChange={(event) => setCell(index, 'lon', event.target.value)}
            />
            {kind.shape !== 'Point' && (
              <Button
                variant="ghost"
                size="sm"
                icon="close"
                aria-label={`Quitar el punto ${index + 1}`}
                onClick={() => changeRows(rows.filter((_, i) => i !== index))}
              />
            )}
          </li>
        ))}
      </ol>
      {kind.shape !== 'Point' && (
        <Button
          variant="ghost"
          size="sm"
          icon="plus"
          onClick={() => changeRows([...rows, { lat: '', lon: '' }])}
        >
          Agregar punto
        </Button>
      )}
      {!allValid && <p className="feature-editor__error">Revise las coordenadas marcadas.</p>}
      <div className="row feature-editor__actions">
        <Button variant="ghost" size="sm" onClick={onCancel} disabled={isPending}>
          Cancelar
        </Button>
        <Button type="submit" size="sm" disabled={!valid || isPending}>
          {isPending ? 'Guardando…' : 'Guardar cambios'}
        </Button>
      </div>
    </form>
  );
}
