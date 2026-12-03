import { Link, Navigate, useLocation } from 'react-router';
import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Icon } from '@/components/ui/Icon';
import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { errorReason } from '@/lib/api/client';
import { formatDateTime, formatDay, formatNumber } from '@/lib/format';
import { SENSOR_VARIABLES, formatVariableValue } from '@/lib/variables';
import { REPORTS_PATH } from '@/app/routes';

import { useDownloadReport, useReport } from './api';
import { VariableRanges } from './components/VariableRanges';
import { shareOf } from './ranges';
import './reports.css';

/**
 * Detalle de un reporte: cifras clave del periodo (con la parte de los riegos completos y de
 * los análisis que recomendaron regar), la comparación de los nodos por variable y una tabla
 * por nodo con promedio, mínimo y máximo de cada variable (la luz, en % del tiempo con luz). Una variable que no
 * venga en el resumen se muestra sin datos en vez de romper la tabla. Se puede imprimir o
 * guardar como PDF desde el navegador (la hoja de impresión oculta la navegación) o
 * descargar en CSV para una hoja de cálculo.
 */
export function ReportDetailPage() {
  // El reporte llega en el estado de la navegación (`reportDetailLink`), no en la dirección.
  const reportId = useLocation().state?.reportId;
  const report = useReport(reportId);
  const download = useDownloadReport();

  function downloadCsv() {
    download.mutate(reportId, {
      onSuccess: (name) => toast.success('Reporte descargado', { description: name }),
      onError: (error) => toast.error('No se pudo descargar', { description: errorReason(error) }),
    });
  }

  if (!reportId) return <Navigate to={REPORTS_PATH} replace />;

  return (
    <>
      <Link to={REPORTS_PATH} className="back-link no-print">
        <Icon name="chevronLeft" /> Reportes
      </Link>
      <QueryState query={report} skeleton={{ count: 2, height: 220 }}>
        {(data) => {
          const { summary } = data;
          const kpis = [
            {
              icon: 'drop',
              value: summary.irrigation.count,
              label: 'riegos',
              detail: `${summary.irrigation.completed} completados`,
              share: shareOf(summary.irrigation.completed, summary.irrigation.count),
            },
            {
              icon: 'waves',
              value: `${formatNumber(summary.irrigation.water_l)} L`,
              label: 'agua aplicada',
              detail: 'estimados con el caudal de cada nodo',
            },
            {
              icon: 'brain',
              value: summary.analysis.runs,
              label: 'análisis',
              detail: `${summary.analysis.recommended} recomendaron regar`,
              share: shareOf(summary.analysis.recommended, summary.analysis.runs),
            },
            { icon: 'bell', value: summary.alerts, label: 'alertas', detail: 'en el periodo' },
          ];
          return (
            <>
              <PageHeader
                eyebrow={`Reporte ${data.id}`}
                title={data.title}
                description={`${formatDay(data.from)} – ${formatDay(data.to)} · generado por ${data.created_by} el ${formatDateTime(data.created_at)}`}
              >
                <div className="report-actions no-print">
                  <Button variant="secondary" icon="printer" onClick={() => window.print()}>
                    Imprimir o guardar PDF
                  </Button>
                  <Button
                    variant="secondary"
                    icon="download"
                    onClick={downloadCsv}
                    disabled={download.isPending}
                  >
                    {download.isPending ? 'Descargando…' : 'Descargar CSV'}
                  </Button>
                </div>
              </PageHeader>

              <ul className="report-kpis">
                {kpis.map((kpi) => (
                  <li key={kpi.label}>
                    <Icon name={kpi.icon} size={20} />
                    <strong className="tabular">{kpi.value}</strong>
                    <span>{kpi.label}</span>
                    <small className="muted">{kpi.detail}</small>
                    {kpi.share != null && (
                      <span className="report-kpis__share" aria-hidden="true">
                        <span style={{ width: `${kpi.share}%` }} />
                      </span>
                    )}
                  </li>
                ))}
              </ul>

              {summary.nodes.length > 0 && (
                <section className="report-section">
                  <h2 className="report-section__title">Comparación por variable</h2>
                  <VariableRanges nodes={summary.nodes} />
                </section>
              )}

              <h2 className="report-section__title">Detalle por nodo</h2>
              {summary.nodes.map((node) => (
                <Card key={node.node_id} eyebrow="Variables del cultivo" title={node.name}>
                  <div className="table-scroll">
                    <table className="report-table">
                      <thead>
                        <tr>
                          <th scope="col">Variable</th>
                          <th scope="col">Promedio</th>
                          <th scope="col">Mínimo</th>
                          <th scope="col">Máximo</th>
                        </tr>
                      </thead>
                      <tbody>
                        {SENSOR_VARIABLES.map((variable) => {
                          const stats = node.variables?.[variable.key];
                          const cell = (value) =>
                            formatVariableValue(variable, value, { short: true }) ?? '—';
                          return (
                            <tr key={variable.key}>
                              <th scope="row">
                                <span
                                  className="report-table__dot"
                                  style={{ background: `var(--var-${variable.tone})` }}
                                />
                                {variable.label}
                                {variable.shortUnit && (
                                  <span className="muted"> · {variable.unit}</span>
                                )}
                              </th>
                              {stats ? (
                                <>
                                  <td data-label="Promedio">{cell(stats.avg)}</td>
                                  <td data-label="Mínimo">{cell(stats.min)}</td>
                                  <td data-label="Máximo">{cell(stats.max)}</td>
                                </>
                              ) : (
                                <td colSpan={3} className="report-table__empty muted">
                                  Sin datos
                                </td>
                              )}
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </Card>
              ))}
            </>
          );
        }}
      </QueryState>
    </>
  );
}
