import { AnimatePresence, motion } from 'motion/react';
import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { formatDateTime } from '@/lib/format';
import { ROLE_DISPLAY, seesAllFarms } from '@/lib/roles';

import { UserEditor } from './UserEditor';
import { UserFarmsEditor } from './UserFarmsEditor';

/**
 * Fila de un usuario. «Editar» abre aquí mismo su nombre, correo y tipo de cuenta (también la
 * propia, sin el tipo). Eliminar pide confirmación en la misma fila (sin ventanas
 * emergentes) porque no se puede deshacer. A un agricultor se le cambian las fincas aquí
 * mismo; a un administrador no, porque ya las ve todas.
 *
 * @param {{
 *   user: { id: number, name: string, email: string, role: string, status: string, last_login_at: string | null, farm_ids?: string[] },
 *   farms: { id: string, name: string, municipality: string }[],
 *   isSelf: boolean,
 *   onDelete: () => void,
 *   isDeleting: boolean,
 *   onSetFarms: (farmIds: string[], close: () => void) => void,
 *   isSavingFarms: boolean,
 *   onUpdate: (changes: object, close: () => void) => void,
 *   isUpdating: boolean,
 * }} props `isSelf`: es la cuenta con la que se inició sesión (no se puede eliminar).
 * `farms`: todas las fincas, para nombrar las asignadas y elegir otras.
 */
export function UserRow({
  user,
  farms,
  isSelf,
  onDelete,
  isDeleting,
  onSetFarms,
  isSavingFarms,
  onUpdate,
  isUpdating,
}) {
  const [confirming, setConfirming] = useState(false);
  // Un solo editor abierto a la vez en la fila: los datos del usuario o sus fincas.
  const [editing, setEditing] = useState(null);
  const editingFarms = editing === 'farms';
  const role = ROLE_DISPLAY[user.role];
  const farmIds = user.farm_ids ?? [];
  const farmNames = farmIds.map(
    (farmId) => farms.find((farm) => farm.id === farmId)?.name ?? farmId,
  );

  return (
    <motion.li
      layout
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0, x: -24 }}
      className="user-row"
    >
      <span className={`avatar avatar--${user.role}`} aria-hidden="true">
        {user.name[0]}
      </span>
      <div className="user-row__body">
        <strong>
          {user.name} {isSelf && <span className="muted">(usted)</span>}
        </strong>
        <span className="muted">{user.email}</span>
        <span className="muted">
          {seesAllFarms(user.role)
            ? 'Ve todas las fincas'
            : `Fincas: ${farmNames.length ? farmNames.join(', ') : 'ninguna asignada'}`}
        </span>
        <div className="row">
          <StatusBadge tone={user.role === 'admin' ? 'info' : 'ok'} icon={role.icon}>
            {role.label}
          </StatusBadge>
          {user.status === 'invited' ? (
            <StatusBadge tone="warning" icon="clock">
              Debe cambiar la contraseña
            </StatusBadge>
          ) : (
            <span className="muted">
              Último ingreso {user.last_login_at ? formatDateTime(user.last_login_at) : '—'}
            </span>
          )}
        </div>
      </div>
      <div className="user-row__actions">
        <Button
          variant="ghost"
          size="sm"
          icon="edit"
          onClick={() => setEditing('user')}
          disabled={editing === 'user' || confirming}
        >
          Editar
        </Button>
        {!isSelf && (
          <AnimatePresence mode="wait" initial={false}>
            {confirming ? (
              <motion.div
                key="confirm"
                className="row"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
              >
                <Button
                  variant="danger"
                  size="sm"
                  icon="trash"
                  onClick={onDelete}
                  disabled={isDeleting}
                >
                  {isDeleting ? 'Eliminando…' : 'Sí, eliminar'}
                </Button>
                <Button variant="ghost" size="sm" onClick={() => setConfirming(false)}>
                  Cancelar
                </Button>
              </motion.div>
            ) : (
              <motion.div
                key="ask"
                className="row"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
              >
                {user.role === 'farmer' && (
                  <Button
                    variant="ghost"
                    size="sm"
                    icon="pin"
                    onClick={() => setEditing('farms')}
                    disabled={editingFarms}
                  >
                    Fincas
                  </Button>
                )}
                <Button variant="ghost" size="sm" icon="trash" onClick={() => setConfirming(true)}>
                  Eliminar
                </Button>
              </motion.div>
            )}
          </AnimatePresence>
        )}
      </div>
      <AnimatePresence initial={false}>
        {editingFarms && (
          <UserFarmsEditor
            key="farms"
            farms={farms}
            initial={farmIds}
            isSaving={isSavingFarms}
            onCancel={() => setEditing(null)}
            onSave={(next) => onSetFarms(next, () => setEditing(null))}
          />
        )}
        {editing === 'user' && (
          <UserEditor
            key="user"
            user={user}
            farms={farms}
            isSelf={isSelf}
            isSaving={isUpdating}
            onCancel={() => setEditing(null)}
            onSave={(changes) => onUpdate(changes, () => setEditing(null))}
          />
        )}
      </AnimatePresence>
    </motion.li>
  );
}
