import { AnimatePresence } from 'motion/react';
import { useState } from 'react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { Icon } from '@/components/ui/Icon';
import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { StatGrid } from '@/components/ui/StatGrid';
import { useFarms } from '@/hooks/useFarms';
import { getSession } from '@/lib/auth/session';
import { errorReason } from '@/lib/api/client';

import { useCreateUser, useDeleteUser, useSetUserFarms, useUpdateUser, useUsers } from './api';
import { UserForm } from './components/UserForm';
import { UserRow } from './components/UserRow';
import { ROLE_FILTERS, filterUsers, userSummary } from './users';
import './system.css';

/**
 * Administración de usuarios. La lista es lo principal: un resumen por tipo de cuenta, búsqueda
 * por nombre o correo y filtro por tipo. **Nuevo usuario** abre el alta (con contraseña
 * temporal), que queda abierta tras crear para poder dar de alta varios seguidos. En la fila se cambian las
 * fincas de un agricultor (P-29).
 */
export function UsersPage() {
  const users = useUsers();
  const createUser = useCreateUser();
  const deleteUser = useDeleteUser();
  const farms = useFarms();
  const farmList = farms.data ?? [];
  const setUserFarms = useSetUserFarms();
  const updateUser = useUpdateUser();
  const currentUserId = getSession()?.user?.id;
  const [creating, setCreating] = useState(false);
  const [query, setQuery] = useState('');
  const [role, setRole] = useState('all');

  function create(user, reset) {
    createUser.mutate(user, {
      onSuccess: (created) => {
        reset();
        toast.success('Usuario creado', {
          description: `Entréguele a ${created.name} su contraseña temporal en persona.`,
        });
      },
      onError: (error) => toast.error('No se pudo crear', { description: errorReason(error) }),
    });
  }

  function remove(user) {
    deleteUser.mutate(user.id, {
      onSuccess: () => toast.success('Usuario eliminado', { description: user.name }),
      onError: (error) => toast.error('No se pudo eliminar', { description: errorReason(error) }),
    });
  }

  function update(user, changes, close) {
    updateUser.mutate(
      { userId: user.id, changes },
      {
        onSuccess: (saved) => {
          close();
          toast.success('Usuario actualizado', { description: saved.name });
        },
        onError: (error) =>
          toast.error('No se pudo actualizar', { description: errorReason(error) }),
      },
    );
  }

  function changeFarms(user, farmIds, close) {
    setUserFarms.mutate(
      { userId: user.id, farmIds },
      {
        onSuccess: () => {
          close();
          toast.success('Fincas actualizadas', { description: user.name });
        },
        onError: (error) =>
          toast.error('No se pudieron cambiar las fincas', { description: errorReason(error) }),
      },
    );
  }

  return (
    <>
      <PageHeader
        eyebrow="Sistema"
        title="Usuarios"
        description="Quién puede entrar a AvoNitor, con qué tipo de cuenta y qué fincas ve."
      >
        {!creating && (
          <Button icon="userPlus" onClick={() => setCreating(true)}>
            Nuevo usuario
          </Button>
        )}
      </PageHeader>
      {creating && (
        <Card
          eyebrow="Nuevo usuario"
          title="Crear cuenta"
          className="users-create"
          action={
            <Button variant="ghost" size="sm" icon="close" onClick={() => setCreating(false)}>
              Cerrar
            </Button>
          }
        >
          <UserForm onCreate={create} isPending={createUser.isPending} farms={farmList} />
        </Card>
      )}
      <QueryState query={users} skeleton={{ count: 3, height: 84 }}>
        {(data) => {
          const summary = userSummary(data);
          const shown = filterUsers(data, { query, role });
          return (
            <div className="users">
              <StatGrid
                items={[
                  { label: 'Usuarios', value: summary.total },
                  { label: 'Agricultores', value: summary.farmers },
                  { label: 'Administradores', value: summary.admins },
                  { label: 'Técnicos', value: summary.technicians },
                  {
                    label: 'Sin primer ingreso',
                    value: summary.pending,
                    note: 'deben cambiar la contraseña temporal',
                    tone: summary.pending > 0 ? 'temp' : undefined,
                  },
                ]}
              />
              <Card eyebrow="Cuentas autorizadas" title={`${shown.length} de ${data.length}`}>
                <div className="users-toolbar">
                  <label className="users-search">
                    <span className="visually-hidden">Buscar usuarios</span>
                    <Icon name="scanEye" size={16} />
                    <input
                      className="input"
                      type="search"
                      placeholder="Buscar por nombre o correo"
                      value={query}
                      onChange={(event) => setQuery(event.target.value)}
                    />
                  </label>
                  <SegmentedControl
                    label="Tipo de cuenta"
                    options={ROLE_FILTERS.map((filter) => ({
                      ...filter,
                      count: {
                        admin: summary.admins,
                        farmer: summary.farmers,
                        technician: summary.technicians,
                      }[filter.value],
                    }))}
                    value={role}
                    onChange={setRole}
                  />
                </div>
                {shown.length === 0 ? (
                  <EmptyState icon="users" message="Ningún usuario coincide con la búsqueda." />
                ) : (
                  <ul className="user-list">
                    <AnimatePresence initial={false}>
                      {shown.map((user) => (
                        <UserRow
                          key={user.id}
                          user={user}
                          farms={farmList}
                          isSelf={user.id === currentUserId}
                          isDeleting={deleteUser.isPending && deleteUser.variables === user.id}
                          onDelete={() => remove(user)}
                          isSavingFarms={
                            setUserFarms.isPending && setUserFarms.variables?.userId === user.id
                          }
                          onSetFarms={(farmIds, close) => changeFarms(user, farmIds, close)}
                          onUpdate={(changes, close) => update(user, changes, close)}
                          isUpdating={
                            updateUser.isPending && updateUser.variables?.userId === user.id
                          }
                        />
                      ))}
                    </AnimatePresence>
                  </ul>
                )}
              </Card>
            </div>
          );
        }}
      </QueryState>
    </>
  );
}
