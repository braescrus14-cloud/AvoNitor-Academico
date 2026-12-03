import { motion } from 'motion/react';
import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { ROLE_DISPLAY, seesAllFarms } from '@/lib/roles';

import { changedFields } from '../editing';
import { FarmPicker } from './FarmPicker';
import { SetupField } from './SetupField';

const ROLE_OPTIONS = Object.keys(ROLE_DISPLAY).map((value) => ({
  value,
  label: ROLE_DISPLAY[value].short,
  icon: ROLE_DISPLAY[value].icon,
}));

/**
 * Edita un usuario dentro de su fila: nombre, correo y, si no es la propia cuenta, el tipo.
 * Al pasar un administrador o un técnico a agricultor pide sus fincas, porque sin ninguna su
 * panel quedaría vacío. Solo envía lo que cambió; las reglas (correo repetido, último administrador) las
 * revisa la API y su motivo se muestra como aviso.
 *
 * @param {{
 *   user: { name: string, email: string, role: string, farm_ids?: string[] },
 *   farms: { id: string, name: string, municipality: string }[],
 *   isSelf: boolean,
 *   onSave: (changes: object) => void,
 *   onCancel: () => void,
 *   isSaving: boolean,
 * }} props `isSelf`: la propia cuenta no cambia de tipo desde aquí, para no quedarse sin panel.
 */
export function UserEditor({ user, farms, isSelf, onSave, onCancel, isSaving }) {
  const [values, setValues] = useState({ name: user.name, email: user.email, role: user.role });
  const [farmIds, setFarmIds] = useState(user.farm_ids ?? []);
  const set = (key) => (value) => setValues((current) => ({ ...current, [key]: value }));
  // A agricultor desde un rol que ve todas las fincas: hay que elegirle las suyas.
  const demoting = seesAllFarms(user.role) && values.role === 'farmer';
  const changes = {
    ...changedFields(user, values),
    ...(demoting ? { farm_ids: farmIds } : {}),
  };
  const complete = values.name.trim() !== '' && values.email.trim() !== '';
  const ready = complete && Object.keys(changes).length > 0 && (!demoting || farmIds.length > 0);

  function submit(event) {
    event.preventDefault();
    if (ready) onSave(changes);
  }

  return (
    <motion.form
      className="user-row__editor stack-sm"
      initial={{ opacity: 0, height: 0 }}
      animate={{ opacity: 1, height: 'auto' }}
      exit={{ opacity: 0, height: 0 }}
      onSubmit={submit}
    >
      <div className="setup-form__pair">
        <SetupField label="Nombre" value={values.name} onChange={set('name')} />
        <SetupField label="Correo" value={values.email} onChange={set('email')} inputMode="email" />
      </div>
      {!isSelf && (
        <SegmentedControl
          label="Tipo de cuenta"
          options={ROLE_OPTIONS}
          value={values.role}
          onChange={set('role')}
        />
      )}
      {seesAllFarms(values.role) && user.role === 'farmer' && (
        <p className="muted">
          {values.role === 'admin' ? 'Un administrador' : 'Un técnico de mantenimiento'} ve todas
          las fincas: deja de tener fincas asignadas.
        </p>
      )}
      {demoting && (
        <>
          <p className="muted">Elija las fincas que verá como agricultor.</p>
          <FarmPicker farms={farms} value={farmIds} onChange={setFarmIds} />
        </>
      )}
      <div className="row">
        <Button type="submit" size="sm" icon="check" disabled={isSaving || !ready}>
          {isSaving ? 'Guardando…' : 'Guardar cambios'}
        </Button>
        <Button variant="ghost" size="sm" onClick={onCancel} disabled={isSaving}>
          Cancelar
        </Button>
      </div>
    </motion.form>
  );
}
