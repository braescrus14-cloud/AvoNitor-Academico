/**
 * Arma los eventos de la finca (actividad del panel y marcas de la línea de tiempo) a partir
 * de lo que ya devolvió la API: alertas, órdenes de riego y ejecuciones del modelo. Solo las
 * ordena y les pone texto; no decide nada.
 */
import { severityDisplay } from '@/lib/alerts';
import { formatDuration } from '@/lib/format';
import { COMMAND_STATUS_DISPLAY, ORIGIN_LABELS } from '@/lib/irrigation';

/**
 * @typedef {{
 *   key: string, kind: 'alert' | 'irrigation' | 'analysis', nodeId: string, at: string,
 *   icon: string, tone: string, title: string, detail: string, to: string,
 * }} ActivityEvent
 */

/**
 * Análisis que vale la pena contar como evento: el primero de cada nodo, los que cambian la
 * recomendación respecto al anterior del mismo nodo y los que alguien pidió a mano. El análisis
 * programado corre cada 30 min por nodo; si todos entran, «Sin riego recomendado» repetido
 * tapa los riegos y las alertas. El historial completo sigue en Análisis.
 *
 * @param {object[]} runs Respuesta de `/analysis/runs`, en cualquier orden.
 * @returns {object[]}
 */
export function keyRuns(runs) {
  const previous = new Map();
  return [...runs]
    .sort((a, b) => Date.parse(a.created_at) - Date.parse(b.created_at))
    .filter((run) => {
      const before = previous.get(run.node_id);
      previous.set(run.node_id, run.irrigation_recommended);
      return (
        before === undefined || before !== run.irrigation_recommended || run.trigger === 'manual'
      );
    });
}

/**
 * Lo que pasó en la finca, para la lista «Eventos clave» y las marcas de la línea de tiempo.
 * De los análisis solo entran los de `keyRuns`.
 *
 * @param {{
 *   alerts?: object[],
 *   commands?: object[],
 *   runs?: object[],
 *   nodeNames?: Record<string, string>,
 *   limit?: number,
 * }} sources Respuestas de `/alerts`, `/irrigation/commands` y `/analysis/runs`.
 * @returns {ActivityEvent[]} Lo más reciente primero.
 */
export function buildActivity({
  alerts = [],
  commands = [],
  runs = [],
  nodeNames = {},
  limit = 8,
}) {
  const name = (nodeId) => nodeNames[nodeId] ?? nodeId;

  const alertEvents = alerts.map((alert) => {
    const severity = severityDisplay(alert.severity);
    return {
      key: `alert-${alert.id}`,
      kind: 'alert',
      nodeId: alert.node_id,
      at: alert.created_at,
      icon: severity.icon,
      tone: severity.tone,
      title: alert.title,
      detail: `Alerta ${severity.label.toLowerCase()} · ${name(alert.node_id)}`,
      to: '/alertas',
    };
  });

  const commandEvents = commands.map((command) => ({
    key: `command-${command.command_id}`,
    kind: 'irrigation',
    nodeId: command.node_id,
    at: command.issued_at,
    icon: command.action === 'start' ? 'drop' : 'valve',
    tone: command.status === 'rejected' ? 'warning' : 'info',
    title:
      command.action === 'start'
        ? `Riego de ${formatDuration(command.duration_s)} en ${name(command.node_id)}`
        : `Válvula cerrada en ${name(command.node_id)}`,
    detail: [
      `Orden ${ORIGIN_LABELS[command.origin].toLowerCase()}`,
      command.status === 'rejected' ? COMMAND_STATUS_DISPLAY.rejected.label : null,
      command.requested_by,
    ]
      .filter(Boolean)
      .join(' · '),
    to: '/riego',
  }));

  const runEvents = keyRuns(runs).map((run) => ({
    key: `run-${run.id}`,
    kind: 'analysis',
    nodeId: run.node_id,
    at: run.created_at,
    icon: 'brain',
    tone: run.irrigation_recommended ? 'info' : 'off',
    title: `${run.irrigation_recommended ? 'Riego recomendado' : 'Sin riego recomendado'} para ${name(run.node_id)}`,
    detail: run.trigger === 'manual' ? 'Análisis a demanda' : 'Análisis programado',
    to: '/analisis',
  }));

  return [...alertEvents, ...commandEvents, ...runEvents]
    .sort((a, b) => Date.parse(b.at) - Date.parse(a.at))
    .slice(0, limit);
}
