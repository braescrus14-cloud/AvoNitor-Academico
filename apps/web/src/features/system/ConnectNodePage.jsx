import { useState } from 'react';
import { useLocation } from 'react-router';
import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { Field } from '@/components/ui/Field';
import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { useDevices } from '@/hooks/useDevices';
import { errorReason } from '@/lib/api/client';

import { useConnectionCheck, usePrepareConnectionCode } from './api';
import { ConnectionCheckList } from './components/ConnectionCheckList';
import { ConnectionCode } from './components/ConnectionCode';
import './system.css';

const keyOf = (node) => `${node.farm_id}/${node.node_id}`;

/**
 * Sistema › Conectar nodo (ADR 0014, docs/diseno/pantallas.md): se elige el nodo, se prepara
 * su código, se pega en el portal del nodo desde el celular y se ve en vivo si quedó conectado.
 * El nodo puede llegar elegido desde Fincas y nodos (`connectNodeLink`).
 */
export function ConnectNodePage() {
  const chosen = useLocation().state;
  const devices = useDevices({ allFarms: true, refetchInterval: false });
  const [selected, setSelected] = useState(
    chosen?.nodeId ? `${chosen.farmId}/${chosen.nodeId}` : '',
  );

  return (
    <>
      <PageHeader
        eyebrow="Sistema"
        title="Conectar nodo"
        description="Prepare el código del nodo, péguelo en su portal desde el celular y vea aquí, en vivo, si quedó conectado."
      />
      <QueryState query={devices} skeleton={{ count: 2, height: 120 }}>
        {(nodes) => {
          if (nodes.length === 0) {
            return <EmptyState icon="chip" message="Registre el nodo en Fincas y nodos primero." />;
          }
          const node = nodes.find((item) => keyOf(item) === selected) ?? nodes[0];
          return (
            <>
              <Field label="Nodo">
                {(props) => (
                  <select
                    {...props}
                    className="input"
                    value={keyOf(node)}
                    onChange={(event) => setSelected(event.target.value)}
                  >
                    {nodes.map((item) => (
                      <option key={keyOf(item)} value={keyOf(item)}>
                        {item.name} ({item.node_id}) · {item.farm_id}
                      </option>
                    ))}
                  </select>
                )}
              </Field>
              <NodeConnection key={keyOf(node)} node={node} />
            </>
          );
        }}
      </QueryState>
    </>
  );
}

/** Los pasos para un nodo; se arma de nuevo al elegir otro (`key`). */
function NodeConnection({ node }) {
  const prepare = usePrepareConnectionCode();
  const prepared = prepare.data;
  const check = useConnectionCheck(node.farm_id, node.node_id, prepared?.prepared_at);

  function prepareCode() {
    prepare.mutate(
      { farmId: node.farm_id, nodeId: node.node_id },
      {
        onError: (error) =>
          toast.error('No se pudo preparar el código', { description: errorReason(error) }),
      },
    );
  }

  return (
    <div className="connect-steps">
      <Card title="1. Prepare el código" eyebrow={node.name}>
        <p className="muted">
          El código trae el servidor, una contraseña nueva, el certificado y los ids de «
          {node.node_id}». Si el nodo ya estaba conectado, sigue con la contraseña anterior hasta
          que la cambie en el servidor.
        </p>
        <Button
          variant={prepared ? 'secondary' : 'primary'}
          icon="refresh"
          onClick={prepareCode}
          disabled={prepare.isPending}
        >
          {prepared ? 'Preparar otro código' : 'Preparar código'}
        </Button>
        {prepared && <ConnectionCode prepared={prepared} />}
      </Card>
      <Card title="2. Configure el nodo con el celular">
        <ol className="connect-howto">
          <li>
            Enchufe el nodo. Si ya estaba configurado, mantenga <b>BOOT</b> 5 s hasta que el LED
            parpadee despacio.
          </li>
          <li>
            Conecte el celular a la red <b>AvoNitor-XXXX</b> (sin contraseña). Si dice «sin
            internet», siga conectado.
          </li>
          <li>
            Toque <b>Configurar Wi-Fi</b>, elija la red de la finca (de 2,4 GHz) y escriba su
            contraseña.
          </li>
          <li>
            Pegue el código en <b>Código de conexión</b> y toque <b>Guardar</b>.
          </li>
          <li>Vuelva a esta pantalla: el LED queda fijo y la prueba de abajo se pone en verde.</li>
        </ol>
      </Card>
      <Card
        title="3. Prueba en vivo"
        eyebrow={prepared ? 'Desde que preparó el código' : 'Últimos 5 min'}
      >
        <ConnectionCheckList query={check} />
      </Card>
    </div>
  );
}
