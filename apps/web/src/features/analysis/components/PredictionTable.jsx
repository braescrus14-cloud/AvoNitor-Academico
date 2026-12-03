import { Fragment, useState } from 'react';

import { Button } from '@/components/ui/Button';
import { Icon } from '@/components/ui/Icon';
import { RecommendationStatus } from '@/components/ui/RecommendationStatus';
import { formatDateTime, formatNumber } from '@/lib/format';

import { PREDICTIONS_PAGE_SIZE, pageOf } from '../predictions';
import { RunInputs } from './RunInputs';

/**
 * Tabla paginada de predicciones: cuándo, nodo, resultado, probabilidad y si fue programada o
 * a demanda. Al tocar una fila se ven el motivo y las variables que usó el modelo. Las columnas
 * tienen ancho fijo y la última página se rellena hasta el tamaño de página, para que la tabla
 * no cambie de forma al pasar de página ni al abrir un detalle.
 *
 * @param {{ runs: object[], nodeNames: Record<string, string> }} props Elementos de
 *   `GET /analysis/runs`, ya filtrados.
 */
export function PredictionTable({ runs, nodeNames }) {
  const [page, setPage] = useState(1);
  const [openId, setOpenId] = useState(null);
  const current = pageOf(runs, page);

  return (
    <>
      <table className="prediction-table">
        <colgroup>
          <col className="prediction-table__col--when" />
          <col className="prediction-table__col--node" />
          <col className="prediction-table__col--result" />
          <col className="prediction-table__col--prob" />
          <col className="prediction-table__col--origin" />
          <col className="prediction-table__col--action" />
        </colgroup>
        <thead>
          <tr>
            <th scope="col">Cuándo</th>
            <th scope="col">Nodo</th>
            <th scope="col">Resultado</th>
            <th scope="col" className="prediction-table__num">
              Prob.
            </th>
            <th scope="col">Origen</th>
            <th scope="col">
              <span className="visually-hidden">Detalle</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {current.items.map((run) => {
            const open = openId === run.id;
            return (
              <Fragment key={run.id}>
                <tr className={open ? 'is-open' : undefined}>
                  <td data-label="Cuándo">{formatDateTime(run.created_at)}</td>
                  <td data-label="Nodo">{nodeNames[run.node_id] ?? run.node_id}</td>
                  <td data-label="Resultado">
                    <RecommendationStatus recommended={run.irrigation_recommended} />
                  </td>
                  <td data-label="Prob." className="prediction-table__num tabular">
                    {typeof run.probability === 'number'
                      ? `${formatNumber(run.probability * 100)} %`
                      : '—'}
                  </td>
                  <td data-label="Origen">
                    <Icon name={run.trigger === 'manual' ? 'play' : 'clock'} size={14} />{' '}
                    {run.trigger === 'manual' ? 'A demanda' : 'Programado'}
                  </td>
                  <td>
                    <Button
                      variant="ghost"
                      size="sm"
                      aria-expanded={open}
                      onClick={() => setOpenId(open ? null : run.id)}
                    >
                      {open ? 'Ocultar' : 'Por qué'}
                    </Button>
                  </td>
                </tr>
                {open && (
                  <tr className="prediction-table__detail">
                    <td colSpan={6}>
                      {/* La rejilla va adentro: una celda con display:grid ignora colSpan. */}
                      <div className="prediction-table__why">
                        {run.reason && <p>{run.reason}</p>}
                        <RunInputs inputs={run.inputs} />
                        <p className="muted">Modelo {run.model_version ?? 'no disponible'}</p>
                      </div>
                    </td>
                  </tr>
                )}
              </Fragment>
            );
          })}
          {current.pages > 1 &&
            Array.from({ length: PREDICTIONS_PAGE_SIZE - current.items.length }, (_, index) => (
              <tr key={`relleno-${index}`} className="prediction-table__filler" aria-hidden="true">
                <td colSpan={6} />
              </tr>
            ))}
        </tbody>
      </table>
      {current.pages > 1 && (
        <nav className="pager" aria-label="Páginas de predicciones">
          <Button
            variant="secondary"
            size="sm"
            icon="chevronLeft"
            disabled={current.page === 1}
            onClick={() => setPage(current.page - 1)}
          >
            Anterior
          </Button>
          <span className="muted tabular">
            Página {current.page} de {current.pages}
          </span>
          <Button
            variant="secondary"
            size="sm"
            disabled={current.page === current.pages}
            onClick={() => setPage(current.page + 1)}
          >
            Siguiente <Icon name="chevronRight" size={14} />
          </Button>
        </nav>
      )}
    </>
  );
}
