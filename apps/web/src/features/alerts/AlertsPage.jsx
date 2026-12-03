import { useState } from 'react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/ui/EmptyState';
import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { useAlerts } from '@/hooks/useAlerts';
import { useNow } from '@/hooks/useNow';
import { alertSummary, filterAlerts, groupAlertsByDay } from '@/lib/alerts';
import { errorReason } from '@/lib/api/client';

import { useAlertFeedback, useUpdateAlertStatus } from './api';
import { AlertDetail } from './components/AlertDetail';
import { AlertFilters } from './components/AlertFilters';
import { AlertItem } from './components/AlertItem';
import { AlertRules } from './components/AlertRules';
import { AlertSummary } from './components/AlertSummary';
import './alerts.css';

/** Pestañas de estado: «Activas» son las que aún requieren atención. */
const VIEWS = {
  active: { label: 'Activas', statuses: ['new', 'seen'] },
  resolved: { label: 'Resueltas', statuses: ['resolved'] },
  all: { label: 'Todas', statuses: [] },
};
const ALL_ALERTS = [];
const STATUS_TOASTS = { seen: 'Alerta marcada como vista', resolved: 'Alerta resuelta' };
const NO_FILTERS = { view: 'active', severities: [], nodeId: '', kind: '', query: '' };
/** Lo que cada recuadro del resumen pone en los filtros al tocarlo. */
const SUMMARY_FILTERS = {
  critical: { ...NO_FILTERS, severities: ['critical'] },
  warning: { ...NO_FILTERS, severities: ['warning'] },
  unseen: { ...NO_FILTERS, view: 'all', query: '' },
  resolved: { ...NO_FILTERS, view: 'resolved' },
};

/**
 * Bandeja de alertas (docs/diseno/pantallas.md, sección 5), como una bandeja de incidentes:
 * arriba las reglas con umbral que las crean, en una fila; luego el resumen, los filtros y la
 * lista agrupada por día, a todo el ancho. Al elegir una alerta, la lista cede la columna de
 * al lado a su detalle con su recorrido y sus acciones (en celular, debajo de la fila). Las
 * alertas llegan solas, sin recargar.
 */
export function AlertsPage() {
  const alerts = useAlerts(ALL_ALERTS);
  const updateStatus = useUpdateAlertStatus();
  const feedback = useAlertFeedback();
  const now = useNow();
  const [filters, setFilters] = useState(NO_FILTERS);
  const [onlyUnseen, setOnlyUnseen] = useState(false);
  const [selectedId, setSelectedId] = useState(null);
  const items = alerts.data ?? [];

  const views = Object.entries(VIEWS).map(([value, view]) => ({
    value,
    label: view.label,
    count: filterAlerts(items, { statuses: view.statuses }).length,
  }));
  const visible = filterAlerts(items, {
    statuses: onlyUnseen ? ['new'] : VIEWS[filters.view].statuses,
    severities: filters.severities,
    nodeId: filters.nodeId,
    kind: filters.kind,
    query: filters.query,
  });
  const selected = visible.find((alert) => alert.id === selectedId) ?? null;
  const nodeIds = [...new Set(items.map((alert) => alert.node_id).filter(Boolean))].sort();
  const filtered =
    onlyUnseen || filters.severities.length > 0 || filters.nodeId || filters.kind || filters.query;

  function changeFilters(changes) {
    setOnlyUnseen(false);
    setFilters((current) => ({ ...current, ...changes }));
  }

  function pickSummary(key) {
    setFilters(SUMMARY_FILTERS[key]);
    setOnlyUnseen(key === 'unseen');
  }

  function changeStatus(alert, status) {
    updateStatus.mutate(
      { id: alert.id, status },
      {
        onSuccess: () => toast.success(STATUS_TOASTS[status], { description: alert.title }),
        onError: (error) =>
          toast.error('No se pudo actualizar la alerta', { description: errorReason(error) }),
      },
    );
  }

  function answer(alert, correct) {
    feedback.mutate(
      { id: alert.id, correct },
      {
        onSuccess: () => toast.success('Gracias por responder', { description: alert.title }),
        onError: (error) =>
          toast.error('No se pudo guardar la respuesta', { description: errorReason(error) }),
      },
    );
  }

  const detail = selected && (
    <AlertDetail
      alert={selected}
      isUpdating={updateStatus.isPending && updateStatus.variables?.id === selected.id}
      onChangeStatus={(status) => changeStatus(selected, status)}
      isAnswering={feedback.isPending && feedback.variables?.id === selected.id}
      onAnswer={(correct) => answer(selected, correct)}
    />
  );

  return (
    <>
      <PageHeader
        eyebrow="Atención"
        title="Alertas"
        description="Lo que requiere atención en la finca, de lo más grave a lo informativo. Las nuevas llegan solas, sin recargar."
      />
      <AlertRules />
      <section className="alert-present" aria-labelledby="alert-present-title">
        <header className="alert-section__head">
          <h2 id="alert-present-title">Alertas presentes</h2>
          <p className="muted">
            Lo que crearon esas reglas y la conexión de los nodos. Elija una para ver qué pasó y qué
            falta por hacer.
          </p>
        </header>
        <QueryState query={alerts} skeleton={{ count: 3, height: 120 }}>
          {() => (
            <div className="stack">
              <AlertSummary summary={alertSummary(items)} onPick={pickSummary} />
              <AlertFilters
                views={views}
                filters={filters}
                nodeIds={nodeIds}
                onChange={changeFilters}
              />
              {filtered && (
                <p className="alert-filters__result muted">
                  {visible.length === 1 ? '1 alerta' : `${visible.length} alertas`}
                  {onlyUnseen && ' sin ver'} con estos filtros.{' '}
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => {
                      setFilters(NO_FILTERS);
                      setOnlyUnseen(false);
                    }}
                  >
                    Quitar filtros
                  </Button>
                </p>
              )}
              {visible.length === 0 ? (
                <EmptyState
                  icon="checkCircle"
                  message={
                    filtered
                      ? 'Ninguna alerta coincide con estos filtros.'
                      : 'Todo en orden: no hay alertas aquí.'
                  }
                />
              ) : (
                <div className={`alert-inbox${selected ? ' has-detail' : ''}`}>
                  <div className="alert-inbox__list">
                    {groupAlertsByDay(visible, now).map((group) => (
                      <section key={group.key} aria-label={group.label}>
                        <h2 className="alert-inbox__day">
                          {group.label}
                          <span className="muted"> · {group.alerts.length}</span>
                        </h2>
                        <ul>
                          {group.alerts.map((alert) => (
                            <li key={alert.id}>
                              <AlertItem
                                alert={alert}
                                selected={alert.id === selected?.id}
                                onSelect={() =>
                                  setSelectedId(alert.id === selected?.id ? null : alert.id)
                                }
                              />
                              {alert.id === selected?.id && (
                                <div className="alert-inbox__inline">{detail}</div>
                              )}
                            </li>
                          ))}
                        </ul>
                      </section>
                    ))}
                  </div>
                  {detail && (
                    <aside className="alert-inbox__detail" aria-label="Detalle de la alerta">
                      {detail}
                    </aside>
                  )}
                </div>
              )}
            </div>
          )}
        </QueryState>
      </section>
    </>
  );
}
