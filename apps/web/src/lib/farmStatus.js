/**
 * Estado de la finca de un vistazo, para el panel de la consola: tres tarjetas que responden
 * lo que pide `pantallas.md` §2 (¿algo falló?, ¿hay que regar?, ¿llegan los datos?). Solo
 * resume lo que ya decide la API (alertas, recomendaciones, nodos en línea); no calcula
 * reglas de negocio.
 *
 * @typedef {{ tone: 'ok' | 'off' | 'info' | 'warning' | 'danger', icon: string,
 *   title: string, detail: string }} StatusTile
 */

import { severityDisplay } from './alerts';
import { formatNumber } from './format';

const plural = (count, one, many) => `${count} ${count === 1 ? one : many}`;
const joinNames = (names) => names.join(', ');

/**
 * ¿Algo falló? Las alertas nuevas, con la más grave al frente.
 *
 * @param {{ severity: string, title: string }[] | undefined} newAlerts Como las da
 *   `GET /alerts`: más graves y más recientes primero. `undefined` = aún no se sabe.
 * @returns {StatusTile}
 */
export function attentionStatus(newAlerts) {
  if (!newAlerts) {
    return {
      tone: 'off',
      icon: 'alert',
      title: 'Alertas sin consultar',
      detail: 'Todavía no hay respuesta del servidor.',
    };
  }
  if (newAlerts.length === 0) {
    return {
      tone: 'ok',
      icon: 'checkCircle',
      title: 'Sin alertas nuevas',
      detail: 'Nada pendiente.',
    };
  }
  const [worst] = newAlerts;
  const severity = severityDisplay(worst.severity);
  return {
    tone: severity.tone,
    icon: severity.icon,
    title: plural(newAlerts.length, 'alerta nueva', 'alertas nuevas'),
    detail: worst.title,
  };
}

/**
 * ¿Hay que regar? Lo que se está regando o, si no, lo que recomienda el modelo.
 *
 * @param {{
 *   irrigating: string[],
 *   recommendations: { node_id: string, irrigation_recommended: boolean,
 *     model_version?: string | null, reason?: string | null }[],
 *   names: Record<string, string>,
 *   liters: number,
 * }} input `irrigating` y `names` con los nombres de los nodos; `liters`, el agua de la ventana.
 * @returns {StatusTile}
 */
export function irrigationStatus({ irrigating, recommendations, names, liters }) {
  const water = `${formatNumber(liters, 0)} L aplicados en la ventana.`;
  if (irrigating.length > 0) {
    return { tone: 'info', icon: 'drop', title: `Regando ${joinNames(irrigating)}`, detail: water };
  }
  const needs = recommendations
    .filter((item) => item.irrigation_recommended)
    .map((item) => names[item.node_id] ?? item.node_id);
  if (needs.length > 0) {
    return {
      tone: 'warning',
      icon: 'drop',
      title:
        needs.length === 1 ? `${needs[0]} necesita riego` : `${needs.length} nodos necesitan riego`,
      detail: 'El modelo recomienda regar.',
    };
  }
  if (recommendations.length === 0) {
    return {
      tone: 'off',
      icon: 'dropOff',
      title: 'Sin recomendación',
      detail: 'El modelo aún no ha analizado.',
    };
  }
  // Sin versión, el core no pudo consultar el modelo: su «no» no es una recomendación.
  const unknown = recommendations.find((item) => item.model_version === null);
  if (unknown) {
    return {
      tone: 'off',
      icon: 'dropOff',
      title: 'Sin recomendación',
      detail: unknown.reason ?? 'No se pudo consultar el modelo.',
    };
  }
  return { tone: 'ok', icon: 'dropOff', title: 'No hace falta regar', detail: water };
}

/**
 * ¿Llegan los datos? Nodos en línea y cuáles no.
 *
 * @param {{ name: string, online: boolean }[]} snapshots
 * @returns {StatusTile}
 */
export function connectionStatus(snapshots) {
  const total = snapshots.length;
  if (total === 0) {
    return {
      tone: 'off',
      icon: 'chip',
      title: 'Sin nodos',
      detail: 'Aún no hay nodos registrados.',
    };
  }
  const offline = snapshots.filter((item) => !item.online).map((item) => item.name);
  const title = `${total - offline.length} de ${plural(total, 'nodo', 'nodos')} en línea`;
  if (offline.length === 0)
    return { tone: 'ok', icon: 'wifi', title, detail: 'Todos mandan datos.' };
  return {
    tone: offline.length === total ? 'danger' : 'warning',
    icon: 'wifiOff',
    title,
    detail: `Sin conexión: ${joinNames(offline)}.`,
  };
}
