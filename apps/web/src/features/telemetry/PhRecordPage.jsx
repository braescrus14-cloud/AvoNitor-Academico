import { useState } from 'react';
import { Link } from 'react-router';

import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { Icon } from '@/components/ui/Icon';
import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { useDevices } from '@/hooks/useDevices';
import { formatDateTime, formatNumber } from '@/lib/format';
import { NODES_PATH } from '@/app/routes';

import { useManualPhReadings } from './api';
import { PhForm } from './components/PhForm';
import { PhNodeCard } from './components/PhNodeCard';
import { phByNode } from './ph';
import './telemetry.css';

/** Registros que se traen: el máximo que entrega la API. */
const PH_FETCH_LIMIT = 100;
/** Filas del historial antes de «Ver todos». */
const VISIBLE_ROWS = 8;
const ALL_NODES = 'all';

/**
 * Registro manual de pH (docs/diseno/pantallas.md, sección 7): el formulario a un lado y, al
 * otro, el último pH de cada nodo sobre la escala y el historial en tabla, filtrable por
 * nodo. Solo se ven los registros de los nodos de la finca elegida.
 */
export function PhRecordPage() {
  const devices = useDevices();
  const readings = useManualPhReadings(PH_FETCH_LIMIT);
  const [nodeFilter, setNodeFilter] = useState(ALL_NODES);
  const [expanded, setExpanded] = useState(false);
  const nodes = devices.data ?? [];
  const nodeNames = Object.fromEntries(nodes.map((device) => [device.node_id, device.name]));
  const farmReadings = (readings.data ?? []).filter((reading) => reading.node_id in nodeNames);
  const summary = phByNode(farmReadings);
  const rows = farmReadings.filter(
    (reading) => nodeFilter === ALL_NODES || reading.node_id === nodeFilter,
  );
  const visibleRows = expanded ? rows : rows.slice(0, VISIBLE_ROWS);

  return (
    <>
      <Link to={NODES_PATH} className="back-link">
        <Icon name="chevronLeft" /> Nodos
      </Link>
      <PageHeader
        eyebrow="Suelo"
        title="Registro de pH"
        description="El nodo no mide pH: anote aquí la lectura de su medidor. Los registros también se ven en Histórico."
      >
        <Link to="/historico" className="button button--secondary button--md">
          <Icon name="chart" size={18} /> Ver en Histórico
        </Link>
      </PageHeader>

      <div className="ph-layout">
        <QueryState
          query={devices}
          isEmpty={(data) => data.length === 0}
          emptyMessage="Registre primero un nodo o lote para asociar la medición."
          skeleton={{ height: 520 }}
        >
          {(data) => <PhForm nodes={data} />}
        </QueryState>

        <div className="stack">
          <Card eyebrow="Por nodo" title="Último pH de cada nodo">
            <QueryState query={readings} skeleton={{ count: 2, height: 120 }}>
              {() => (
                <div className="ph-nodes">
                  {nodes.map((node) => (
                    <PhNodeCard
                      key={node.node_id}
                      name={node.name}
                      summary={summary[node.node_id]}
                    />
                  ))}
                </div>
              )}
            </QueryState>
          </Card>

          <Card variant="soft" eyebrow="Historial" title="Registros de pH">
            {nodes.length > 1 && (
              <SegmentedControl
                label="Nodo"
                value={nodeFilter}
                onChange={(value) => {
                  setNodeFilter(value);
                  setExpanded(false);
                }}
                options={[
                  { value: ALL_NODES, label: 'Todos' },
                  ...nodes.map((node) => ({ value: node.node_id, label: node.name })),
                ]}
              />
            )}
            <QueryState query={readings} skeleton={{ count: 3, height: 44 }}>
              {() =>
                rows.length === 0 ? (
                  <EmptyState icon="flask" message="Aún no hay mediciones de pH." />
                ) : (
                  <>
                    <table className="ph-table">
                      <thead>
                        <tr>
                          <th scope="col">Fecha</th>
                          <th scope="col">Nodo</th>
                          <th scope="col" className="ph-table__num">
                            pH
                          </th>
                          <th scope="col">Notas</th>
                        </tr>
                      </thead>
                      <tbody>
                        {visibleRows.map((reading) => (
                          <tr key={reading.id}>
                            <td data-label="Fecha">{formatDateTime(reading.measured_at)}</td>
                            <td data-label="Nodo">{nodeNames[reading.node_id]}</td>
                            <td data-label="pH" className="ph-table__num tabular">
                              <strong>{formatNumber(reading.value, 1)}</strong>
                            </td>
                            <td data-label="Notas" className="muted">
                              {reading.notes ?? '—'}
                              {reading.created_by && (
                                <span className="ph-table__by">{reading.created_by}</span>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                    {rows.length > VISIBLE_ROWS && (
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => setExpanded((value) => !value)}
                      >
                        {expanded ? 'Ver menos' : `Ver todos (${rows.length})`}
                      </Button>
                    )}
                  </>
                )
              }
            </QueryState>
          </Card>
        </div>
      </div>
    </>
  );
}
