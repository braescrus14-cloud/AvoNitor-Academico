import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { parseDecimalInput } from '@/lib/format';

import { changedFields } from '../editing';

import { SetupField } from './SetupField';
import { PUBLIC_ID_HINT, decimalError, publicIdError } from './setupValues';

/** Texto de una coordenada guardada para el campo; vacío si el nodo no tiene. */
const coordinateText = (value) => (value === null || value === undefined ? '' : String(value));

/**
 * Alta o edición de un nodo en uno de los lotes de la finca. Las coordenadas son opcionales,
 * pero van las dos o ninguna; sin ellas el mapa lo dibuja alrededor de la finca. Con `node`
 * edita: el identificador queda fijo, porque es el que tiene configurado el nodo en su portal,
 * y solo se envía lo que cambió.
 *
 * @param {{
 *   plots: { name: string }[],
 *   onCreate?: (node: object) => void,
 *   node?: { node_id: string, name: string, lot: string, latitude: number | null,
 *     longitude: number | null },
 *   onSave?: (changes: object) => void,
 *   onCancel: () => void,
 *   isPending: boolean,
 * }} props `onCreate` para el alta; `node` y `onSave` para editar.
 */
export function NodeForm({ plots, onCreate, node, onSave, onCancel, isPending }) {
  const [plot, setPlot] = useState(node?.lot ?? plots[0]?.name ?? '');
  const [nodeId, setNodeId] = useState(node?.node_id ?? '');
  const [name, setName] = useState(node?.name ?? '');
  const [latitude, setLatitude] = useState(coordinateText(node?.latitude));
  const [longitude, setLongitude] = useState(coordinateText(node?.longitude));
  const idError = node ? undefined : publicIdError(nodeId);
  const onlyOne = (latitude.trim() === '') !== (longitude.trim() === '');
  const coordinateError = onlyOne ? 'Escriba la latitud y la longitud, o ninguna.' : undefined;
  const latitudeError = decimalError(latitude);
  const longitudeError = decimalError(longitude) ?? coordinateError;
  const parsed = {
    plot,
    name: name.trim(),
    latitude: parseDecimalInput(latitude),
    longitude: parseDecimalInput(longitude),
  };
  // Al editar, una coordenada vacía no se envía: la API no borra la ubicación con un null.
  const changes = node
    ? Object.fromEntries(
        Object.entries(
          changedFields(
            {
              plot: node.lot,
              name: node.name,
              latitude: node.latitude ?? null,
              longitude: node.longitude ?? null,
            },
            parsed,
          ),
        ).filter(([, value]) => value !== null),
      )
    : null;
  // La API pide la latitud y la longitud juntas (422 con una sola): si cambió una, van las dos.
  if (changes && ('latitude' in changes || 'longitude' in changes)) {
    changes.latitude = parsed.latitude;
    changes.longitude = parsed.longitude;
  }
  const valid =
    plot &&
    nodeId &&
    !idError &&
    name.trim() !== '' &&
    !latitudeError &&
    !longitudeError &&
    (!changes || Object.keys(changes).length > 0);

  function submit(event) {
    event.preventDefault();
    if (!valid) return;
    if (node) {
      onSave(changes);
      return;
    }
    onCreate({ node_id: nodeId, ...parsed });
  }

  return (
    <form className="setup-form setup-form--inline" onSubmit={submit}>
      <div className="field">
        <span className="field__label">Lote</span>
        <SegmentedControl
          label="Lote del nodo"
          options={plots.map((item) => ({ value: item.name, label: item.name }))}
          value={plot}
          onChange={setPlot}
        />
      </div>
      {node ? (
        <>
          <p className="muted setup-form__fixed">
            Identificador <strong>{node.node_id}</strong>: no se cambia, es el que tiene configurado
            el nodo en su portal.
          </p>
          <SetupField label="Nombre" value={name} onChange={setName} placeholder="Nodo 03" />
        </>
      ) : (
        <div className="setup-form__pair">
          <SetupField
            label="Identificador"
            value={nodeId}
            onChange={setNodeId}
            placeholder="nodo-03"
            hint={PUBLIC_ID_HINT}
            error={idError}
          />
          <SetupField label="Nombre" value={name} onChange={setName} placeholder="Nodo 03" />
        </div>
      )}
      <div className="setup-form__pair">
        <SetupField
          label="Latitud, opcional"
          value={latitude}
          onChange={setLatitude}
          inputMode="decimal"
          error={latitudeError}
        />
        <SetupField
          label="Longitud, opcional"
          value={longitude}
          onChange={setLongitude}
          inputMode="decimal"
          error={longitudeError}
        />
      </div>
      <div className="row setup-form__actions">
        <Button variant="ghost" onClick={onCancel} disabled={isPending}>
          Cancelar
        </Button>
        <Button type="submit" disabled={!valid || isPending}>
          {isPending ? 'Guardando…' : node ? 'Guardar cambios' : 'Registrar nodo'}
        </Button>
      </div>
    </form>
  );
}
