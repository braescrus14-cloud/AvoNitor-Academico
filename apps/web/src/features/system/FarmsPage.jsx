import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router';
import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { StatGrid } from '@/components/ui/StatGrid';
import { useDevices } from '@/hooks/useDevices';
import { useFarms } from '@/hooks/useFarms';
import { errorReason } from '@/lib/api/client';
import { getSession } from '@/lib/auth/session';
import { isSystemAdmin } from '@/lib/roles';
import { selectFarm } from '@/lib/currentFarm';

import { useCreateFarm, useSetUserFarms, useUsers } from './api';
import { FarmForm } from './components/FarmForm';
import { FarmSetupItem } from './components/FarmSetupItem';
import { NewFarmCard } from './components/NewFarmCard';
import { farmsSummary } from './farmsSummary';
import { assignableFarmers, farmAssignments } from './newFarm';
import './system.css';

/**
 * Fincas, lotes y nodos para el administrador, con el alta de cada uno (lo mismo que el
 * comando `avonitor-farm`). Las fincas son lo principal: un resumen de fincas y nodos en línea
 * y una tarjeta por finca con sus lotes y el estado de cada nodo. **Nueva finca** abre el
 * alta; también llega abierta desde «Agregar finca» en el botón de la finca de la barra
 * (`newFarmLink`). Una finca nueva arranca con las reglas de alerta por defecto; al crearla se
 * eligen los agricultores que la verán y se puede pasar a verla.
 *
 * El técnico de mantenimiento [PROVISIONAL] usa la misma pantalla para registrar y editar
 * nodos; las fincas y los lotes los cambia solo el administrador (la API le responde 403).
 */
export function FarmsPage() {
  const canManageFarms = isSystemAdmin(getSession()?.user);
  const location = useLocation();
  const navigate = useNavigate();
  const farms = useFarms();
  const devices = useDevices({ allFarms: true });
  // `GET /users` es solo del administrador: el técnico no la pide.
  const users = useUsers({ enabled: canManageFarms });
  const createFarm = useCreateFarm();
  const setUserFarms = useSetUserFarms();
  const wantsCreate = canManageFarms && Boolean(location.state?.createFarm);
  const [creating, setCreating] = useState(wantsCreate);
  const [created, setCreated] = useState(null);
  const [isAssigning, setIsAssigning] = useState(false);

  const [openedFor, setOpenedFor] = useState(wantsCreate ? location.key : null);

  // «Agregar finca» también se toca estando ya en esta pantalla, que entonces no se vuelve a
  // montar: cada navegación nueva con `createFarm` abre el alta.
  if (wantsCreate && openedFor !== location.key) {
    setOpenedFor(location.key);
    setCreating(true);
  }

  // El estado se limpia del historial para que «Atrás» o «Adelante» no abran el alta otra vez.
  useEffect(() => {
    if (wantsCreate) navigate(location.pathname, { replace: true, state: null });
  }, [wantsCreate, location.pathname, navigate]);

  function create(farm, reset) {
    createFarm.mutate(farm, {
      onSuccess: (saved) => {
        reset();
        setCreating(false);
        setCreated(saved);
        toast.success('Finca creada', {
          description: `${saved.name}: elija quién la verá y agregue sus lotes y nodos.`,
        });
      },
      onError: (error) => toast.error('No se pudo crear', { description: errorReason(error) }),
    });
  }

  async function assign(userIds) {
    setIsAssigning(true);
    try {
      for (const change of farmAssignments(users.data ?? [], userIds, created.id)) {
        await setUserFarms.mutateAsync(change);
      }
      toast.success('Acceso dado', {
        description: `${userIds.length === 1 ? 'Un agricultor ya ve' : `${userIds.length} agricultores ya ven`} ${created.name}.`,
      });
      setCreated(null);
    } catch (error) {
      toast.error('No se pudo dar acceso', { description: errorReason(error) });
    } finally {
      setIsAssigning(false);
    }
  }

  function viewCreated() {
    selectFarm(created.id);
    navigate('/');
  }

  return (
    <>
      <PageHeader
        eyebrow="Sistema"
        title="Fincas y nodos"
        description="Las fincas con sus lotes y nodos. El identificador de la finca y el del nodo son los que se configuran en el portal del nodo."
      >
        {canManageFarms && !creating && (
          <Button icon="plus" onClick={() => setCreating(true)}>
            Nueva finca
          </Button>
        )}
      </PageHeader>
      {creating && (
        <Card
          eyebrow="Nueva finca"
          title="Crear finca"
          className="farms-create"
          action={
            <Button variant="ghost" size="sm" icon="close" onClick={() => setCreating(false)}>
              Cerrar
            </Button>
          }
        >
          <FarmForm onCreate={create} isPending={createFarm.isPending} />
        </Card>
      )}
      {created && (
        <NewFarmCard
          farm={created}
          farmers={assignableFarmers(users.data ?? [])}
          onAssign={assign}
          onView={viewCreated}
          onClose={() => setCreated(null)}
          isSaving={isAssigning}
        />
      )}
      <QueryState
        query={farms}
        isEmpty={(items) => items.length === 0}
        emptyMessage={
          canManageFarms
            ? 'Aún no hay fincas. Cree la primera con «Nueva finca».'
            : 'Aún no hay fincas. Las da de alta el administrador del sistema.'
        }
        emptyIcon="trees"
        skeleton={{ count: 2, height: 160 }}
      >
        {(items) => {
          const summary = farmsSummary(items, devices.data ?? []);
          return (
            <div className="farms">
              <StatGrid
                items={[
                  { label: 'Fincas', value: summary.farms },
                  { label: 'Nodos', value: summary.nodes },
                  {
                    label: 'En línea',
                    value: summary.online,
                    note: `de ${summary.nodes} nodos`,
                    tone: summary.online < summary.nodes ? 'temp' : 'soil',
                  },
                ]}
              />
              <ul className="farm-setup-list">
                {items.map((farm) => (
                  <FarmSetupItem
                    key={farm.id}
                    farm={farm}
                    counts={summary.byFarm[farm.id]}
                    canManageFarms={canManageFarms}
                    nodes={(devices.data ?? []).filter((node) => node.farm_id === farm.id)}
                  />
                ))}
              </ul>
            </div>
          );
        }}
      </QueryState>
    </>
  );
}
