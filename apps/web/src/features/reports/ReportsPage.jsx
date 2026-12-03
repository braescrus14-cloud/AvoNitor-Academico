import { AnimatePresence, motion } from 'motion/react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router';
import { toast } from 'sonner';

import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { Icon } from '@/components/ui/Icon';
import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { useDevices } from '@/hooks/useDevices';
import { formatDateTime, formatDay } from '@/lib/format';
import { errorReason } from '@/lib/api/client';
import { reportDetailLink } from '@/app/routes';

import { useCreateReport, useReports } from './api';
import { ReportForm } from './components/ReportForm';
import './reports.css';

/**
 * Reportes de monitoreo: generar uno nuevo y consultar los anteriores, con búsqueda por
 * nombre o autor cuando hay varios.
 */
export function ReportsPage() {
  const navigate = useNavigate();
  const devices = useDevices();
  const reports = useReports();
  const createReport = useCreateReport();
  const [query, setQuery] = useState('');
  const needle = query.trim().toLowerCase();

  function create(report) {
    createReport.mutate(report, {
      onSuccess: (created) => {
        toast.success('Reporte listo', { description: created.title });
        const { to, state } = reportDetailLink(created.id);
        navigate(to, { state });
      },
      onError: (error) => toast.error('No se pudo generar', { description: errorReason(error) }),
    });
  }

  return (
    <>
      <PageHeader
        eyebrow="Supervisión"
        title="Reportes"
        description="Resumen del monitoreo por periodo: variables, riegos, agua, análisis y alertas."
      />

      <div className="reports-layout">
        <QueryState query={devices} skeleton={{ height: 420 }}>
          {(data) => (
            <ReportForm nodes={data} onCreate={create} isPending={createReport.isPending} />
          )}
        </QueryState>

        <Card variant="soft" eyebrow="Historial" title="Reportes generados">
          <QueryState
            query={reports}
            isEmpty={(data) => data.length === 0}
            emptyMessage="Aún no hay reportes. Genere el primero."
            emptyIcon="report"
            skeleton={{ count: 3, height: 76 }}
          >
            {(data) => {
              const found = data.filter(
                (report) =>
                  !needle ||
                  report.title.toLowerCase().includes(needle) ||
                  report.created_by?.toLowerCase().includes(needle),
              );
              return (
                <>
                  {data.length > 3 && (
                    <label className="report-search">
                      <span className="visually-hidden">Buscar reportes</span>
                      <Icon name="scanEye" size={16} />
                      <input
                        className="input"
                        type="search"
                        placeholder={`Buscar entre ${data.length} reportes`}
                        value={query}
                        onChange={(event) => setQuery(event.target.value)}
                      />
                    </label>
                  )}
                  {found.length === 0 ? (
                    <EmptyState icon="report" message="Ningún reporte coincide con la búsqueda." />
                  ) : (
                    <ul className="report-list">
                      <AnimatePresence initial={false}>
                        {found.map((report) => (
                          <motion.li
                            key={report.id}
                            layout
                            initial={{ opacity: 0, y: -8 }}
                            animate={{ opacity: 1, y: 0 }}
                          >
                            <Link {...reportDetailLink(report.id)} className="report-list__item">
                              <span className="report-list__icon">
                                <Icon name="report" size={22} />
                              </span>
                              <span>
                                <strong>{report.title}</strong>
                                <span className="muted">
                                  {formatDay(report.from)} – {formatDay(report.to)} ·{' '}
                                  {report.node_ids.length}{' '}
                                  {report.node_ids.length === 1 ? 'nodo' : 'nodos'}
                                </span>
                                <span className="muted">
                                  {report.created_by} · {formatDateTime(report.created_at)}
                                </span>
                              </span>
                              <Icon name="chevronRight" />
                            </Link>
                          </motion.li>
                        ))}
                      </AnimatePresence>
                    </ul>
                  )}
                </>
              );
            }}
          </QueryState>
        </Card>
      </div>
    </>
  );
}
