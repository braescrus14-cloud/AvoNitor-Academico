import { motion } from 'motion/react';
import { useState } from 'react';

import { Button } from '@/components/ui/Button';

import { FarmPicker } from './FarmPicker';

/**
 * Cambia las fincas de un agricultor ya creado, dentro de su fila (P-29). Parte de las que
 * tiene; no deja guardar sin ninguna porque su panel quedaría vacío.
 *
 * @param {{
 *   farms: { id: string, name: string, municipality: string }[],
 *   initial: string[],
 *   onSave: (farmIds: string[]) => void,
 *   onCancel: () => void,
 *   isSaving: boolean,
 * }} props `initial`: fincas asignadas hoy (`mqtt_farm_id`).
 */
export function UserFarmsEditor({ farms, initial, onSave, onCancel, isSaving }) {
  const [farmIds, setFarmIds] = useState(initial);
  const unchanged =
    farmIds.length === initial.length && farmIds.every((farmId) => initial.includes(farmId));

  return (
    <motion.div
      className="user-row__editor stack-sm"
      initial={{ opacity: 0, height: 0 }}
      animate={{ opacity: 1, height: 'auto' }}
      exit={{ opacity: 0, height: 0 }}
    >
      <FarmPicker farms={farms} value={farmIds} onChange={setFarmIds} />
      <div className="row">
        <Button
          size="sm"
          icon="check"
          onClick={() => onSave(farmIds)}
          disabled={isSaving || farmIds.length === 0 || unchanged}
        >
          {isSaving ? 'Guardando…' : 'Guardar fincas'}
        </Button>
        <Button variant="ghost" size="sm" onClick={onCancel} disabled={isSaving}>
          Cancelar
        </Button>
      </div>
    </motion.div>
  );
}
