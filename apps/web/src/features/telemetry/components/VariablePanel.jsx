import { motion } from 'motion/react';

import { Card } from '@/components/ui/Card';
import { QueryState } from '@/components/ui/QueryState';
import { useHistories } from '@/hooks/useHistory';
import { useRecentReadings } from '@/hooks/useRecentReadings';

import { CompareChart } from './CompareChart';
import { CompareSummary } from './CompareSummary';
import { HistoryChart } from './HistoryChart';
import { HistorySummary } from './HistorySummary';
import { LiveHistoryChart } from './LiveHistoryChart';

/** Lecturas de la vista en vivo: media hora a 5 s en el simulador. */
const LIVE_READINGS = 360;

/**
 * La tarjeta de una variable en el histórico. Con un nodo, su promedio, mínimo y máximo y la
 * gráfica con la banda; con varios, la tabla de los tres valores por nodo y una línea por
 * nodo. En vivo muestra las lecturas crudas del primer nodo elegido.
 *
 * @param {{
 *   variable: object,
 *   nodeIds: string[],
 *   nodeNames: Record<string, string>,
 *   range: { from: string, to: string } | null,
 *   isLive: boolean,
 * }} props `variable` es una definición de lib/variables.js.
 */
export function VariablePanel({ variable, nodeIds, nodeNames, range, isLive }) {
  // El pH es un registro manual: no tiene lecturas en vivo.
  const live = useRecentReadings(isLive && !variable.manual ? nodeIds[0] : undefined, {
    limit: LIVE_READINGS,
  });
  const histories = useHistories({
    nodeIds: isLive ? [] : nodeIds,
    variable: variable.key,
    from: range?.from,
    to: range?.to,
  });
  const compared = nodeIds.length > 1;
  // En vivo la luz es un estado (Iluminado u Oscuro), sin unidad; agregada, un %.
  const title = isLive && variable.states ? variable.label : `${variable.label} (${variable.unit})`;
  const eyebrow = variable.manual
    ? 'Registro manual'
    : isLive
      ? `En vivo · ${nodeNames[nodeIds[0]] ?? nodeIds[0]}`
      : compared
        ? `Comparación de ${nodeIds.length} nodos`
        : (nodeNames[nodeIds[0]] ?? nodeIds[0]);

  let body;
  if (isLive && variable.manual) {
    body = (
      <p className="muted">
        El pH se registra a mano, no lo envía el nodo: elija un periodo para ver sus registros.
      </p>
    );
  } else if (isLive) {
    body = (
      <QueryState
        query={live}
        isEmpty={(recent) => recent.readings.length === 0}
        emptyMessage="El nodo aún no ha enviado lecturas."
        emptyIcon={variable.icon}
        skeleton={{ height: 280 }}
      >
        {(recent) => <LiveHistoryChart readings={recent.readings} variable={variable} />}
      </QueryState>
    );
  } else if (!range) {
    body = <p className="muted">Elija las fechas para ver la gráfica.</p>;
  } else {
    body = (
      <QueryState
        query={histories}
        isEmpty={(series) => series.every((item) => item.points.length === 0)}
        emptyMessage={
          variable.manual
            ? 'No hay registros de pH en este periodo.'
            : 'No hay lecturas en este periodo.'
        }
        emptyIcon={variable.icon}
        skeleton={{ height: 280 }}
      >
        {(series) =>
          compared ? (
            <>
              <CompareSummary series={series} variable={variable} nodeNames={nodeNames} />
              <CompareChart series={series} variable={variable} nodeNames={nodeNames} />
            </>
          ) : (
            <>
              <HistorySummary summary={series[0].summary} variable={variable} />
              <HistoryChart
                points={series[0].points}
                variable={variable}
                interval={series[0].interval}
              />
            </>
          )
        }
      </QueryState>
    );
  }

  // Al cambiar el periodo o los nodos, la gráfica nueva entra subiendo en vez de saltar. Las
  // líneas de Recharts no se animan: su trazo depende de requestAnimationFrame y, si el
  // navegador lo frena (ventana tapada) o llega una consulta a mitad, queda dibujado a medias.
  const view = `${isLive ? 'live' : `${range?.from}-${range?.to}`}-${nodeIds.join(',')}`;
  return (
    <Card eyebrow={eyebrow} title={title} className="history-panel">
      <motion.div
        key={view}
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35, ease: 'easeOut' }}
      >
        {body}
      </motion.div>
    </Card>
  );
}
