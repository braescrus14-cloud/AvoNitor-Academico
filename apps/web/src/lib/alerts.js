import { formatNumber } from './format';
import { getVariable } from './variables';

/**
 * Cómo se presenta cada severidad y estado de alerta. Rojo solo para `critical` y ámbar para
 * `warning`, como pide la guía visual; la palabra siempre acompaña al color.
 */
export const SEVERITY_DISPLAY = {
  critical: { label: 'Crítica', tone: 'danger', icon: 'critical' },
  warning: { label: 'Advertencia', tone: 'warning', icon: 'alert' },
  info: { label: 'Informativa', tone: 'info', icon: 'info' },
};

export const ALERT_STATUS_DISPLAY = {
  new: { label: 'Nueva', tone: 'warning' },
  seen: { label: 'Vista', tone: 'info' },
  resolved: { label: 'Resuelta', tone: 'ok' },
};

/**
 * Cuántas alertas hay por nodo, para los contadores del mapa y de las listas.
 *
 * @param {{ node_id: string }[] | undefined} alerts
 * @returns {Record<string, number>}
 */
export function countAlertsByNode(alerts = []) {
  return alerts.reduce(
    (counts, alert) => ({ ...counts, [alert.node_id]: (counts[alert.node_id] ?? 0) + 1 }),
    {},
  );
}

/**
 * Severidad con la que se muestra una alerta. Una que la web aún no conoce (la API agregó
 * una nueva) se muestra como informativa en vez de romper la pantalla.
 *
 * @param {string} severity
 * @returns {{ label: string, tone: string, icon: string }}
 */
export function severityDisplay(severity) {
  return SEVERITY_DISPLAY[severity] ?? SEVERITY_DISPLAY.info;
}

/** Cómo se escribe cada operador de una regla con umbral. */
const OPERATOR_SYMBOLS = { '<': '<', '<=': '≤', '>': '>', '>=': '≥' };

/**
 * Condición de una regla escrita para leer: «Humedad del suelo ≤ 45 %». Una variable que la
 * web no conoce se muestra con su clave en vez de romper la pantalla.
 *
 * @param {{ metric_key: string, operator: string, threshold_value: number }} rule
 * @returns {string}
 */
export function ruleCondition(rule) {
  const { label, threshold } = ruleParts(rule);
  return `${label} ${threshold}`;
}

/**
 * La condición de una regla en partes, para la tarjeta de la regla: la variable (nombre e
 * ícono) y el umbral con su símbolo y unidad («≤ 45 %»).
 *
 * @param {{ metric_key: string, operator: string, threshold_value: number }} rule
 * @returns {{ label: string, icon: string, threshold: string }}
 */
export function ruleParts(rule) {
  const variable = getVariable(rule.metric_key);
  const symbol = OPERATOR_SYMBOLS[rule.operator] ?? rule.operator;
  // Un umbral entero se escribe sin decimales («45 %», no «45,0 %»).
  const value = formatNumber(rule.threshold_value, Number.isInteger(rule.threshold_value) ? 0 : 1);
  return {
    label: variable?.label ?? rule.metric_key,
    icon: variable?.icon ?? 'activity',
    threshold: `${symbol} ${value} ${variable?.unit ?? ''}`.trim(),
  };
}

/** Qué generó cada alerta (`kind` de `GET /alerts`), dicho para el agricultor. */
export const KIND_DISPLAY = {
  node_offline: { label: 'Conexión', icon: 'wifiOff' },
  irrigation_failed: { label: 'Riego', icon: 'drop' },
  threshold: { label: 'Límite', icon: 'activity' },
  anomaly: { label: 'Revisión automática', icon: 'brain' },
};

/** Qué revisó el detector `quality` en una alerta `anomaly` (`check_key`, ADR 0013). */
export const QUALITY_CHECKS = {
  soil_stuck: 'La sonda del suelo parece trabada',
  soil_disconnected: 'La sonda del suelo parece desconectada',
  soil_saturated: 'La sonda del suelo marca 100 % todo el tiempo',
  soil_jump: 'Cambio brusco en la humedad del suelo',
  light_never: 'El sensor de luz no está viendo el día',
  light_at_night: 'El sensor de luz detecta luz de noche',
  air_sensor_missing: 'El sensor del aire no responde',
};

const EVIDENCE = {
  hours: { label: 'Cuánto tiempo', format: (value) => `${formatNumber(value, 0)} h` },
  soil_moisture_pct: { label: 'Lo que marca', format: (value) => `${formatNumber(value, 1)} %` },
  from_pct: { label: 'Antes', format: (value) => `${formatNumber(value, 1)} %` },
  to_pct: { label: 'Después', format: (value) => `${formatNumber(value, 1)} %` },
};

/**
 * Los números en que se basa una alerta del modelo, para mostrarlos con nombre y unidad. Uno
 * que la web aún no conoce se muestra con su clave.
 *
 * @param {Record<string, number> | null | undefined} evidence `evidence` de `GET /alerts`.
 * @returns {{ label: string, value: string }[]}
 */
export function anomalyEvidence(evidence) {
  return Object.entries(evidence ?? {}).map(([key, value]) => {
    const known = EVIDENCE[key];
    return known
      ? { label: known.label, value: known.format(value) }
      : { label: key, value: formatNumber(value) };
  });
}

/**
 * Tipo con el que se muestra una alerta; uno que la web aún no conoce se muestra genérico.
 *
 * @param {string} kind
 */
export const kindDisplay = (kind) => KIND_DISPLAY[kind] ?? { label: 'Otra', icon: 'alert' };

/**
 * Las alertas que pasan los filtros de la bandeja, en el orden de la API. Un filtro vacío no
 * filtra; la búsqueda mira el título, la descripción y el nodo, sin distinguir mayúsculas
 * ni tildes.
 *
 * @param {object[]} alerts Elementos de `GET /alerts`.
 * @param {{ statuses?: string[], severities?: string[], nodeId?: string, kind?: string, query?: string }} filters
 */
export function filterAlerts(alerts, { statuses, severities, nodeId, kind, query } = {}) {
  const words = normalize(query ?? '')
    .split(/\s+/)
    .filter(Boolean);
  return alerts.filter((alert) => {
    if (statuses?.length && !statuses.includes(alert.status)) return false;
    if (severities?.length && !severities.includes(alert.severity)) return false;
    if (nodeId && alert.node_id !== nodeId) return false;
    if (kind && alert.kind !== kind) return false;
    const text = normalize(`${alert.title} ${alert.description} ${alert.node_id ?? ''}`);
    return words.every((word) => text.includes(word));
  });
}

const normalize = (text) => text.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();

const dayKey = (date) =>
  `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
const dayLabel = new Intl.DateTimeFormat('es-CO', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
});

/**
 * Agrupa las alertas por el día (hora local) en que llegaron, conservando su orden dentro de
 * cada grupo. Los grupos van del día más reciente al más viejo y se titulan «Hoy», «Ayer» o
 * la fecha.
 *
 * @param {{ created_at: string }[]} alerts
 * @param {number} now Milisegundos de época.
 * @returns {{ key: string, label: string, alerts: object[] }[]}
 */
export function groupAlertsByDay(alerts, now) {
  const today = dayKey(new Date(now));
  const yesterday = dayKey(new Date(now - 24 * 60 * 60 * 1000));
  const groups = new Map();
  for (const alert of alerts) {
    const date = new Date(alert.created_at);
    const key = dayKey(date);
    if (!groups.has(key)) {
      const label = key === today ? 'Hoy' : key === yesterday ? 'Ayer' : dayLabel.format(date);
      groups.set(key, { key, label, alerts: [] });
    }
    groups.get(key).alerts.push(alert);
  }
  return [...groups.values()].sort((a, b) => b.key.localeCompare(a.key));
}

/**
 * Cuántas alertas activas hay de cada severidad, cuántas siguen sin ver y cuántas están
 * resueltas: el resumen de arriba de la bandeja.
 *
 * @param {{ status: string, severity: string }[]} alerts
 */
export function alertSummary(alerts = []) {
  const active = alerts.filter((alert) => alert.status !== 'resolved');
  return {
    critical: active.filter((alert) => alert.severity === 'critical').length,
    warning: active.filter((alert) => alert.severity === 'warning').length,
    unseen: alerts.filter((alert) => alert.status === 'new').length,
    resolved: alerts.length - active.length,
  };
}
