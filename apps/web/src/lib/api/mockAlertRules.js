import { getVariable } from '@/lib/variables';

/**
 * Reglas de alerta del simulador: las mismas con las que arranca una finca en el core
 * (`domains/alerts/defaults.py`). El simulador deja ajustarlas (`editable`) para mostrar el
 * flujo; en el servidor lo decide `API_ALERT_RULES_FARMERS_CAN_EDIT` [PROVISIONAL].
 *
 * @returns {object[]}
 */
export function createAlertRuleSeeds() {
  return [
    ['Suelo seco', 'soil_moisture_pct', '<=', 45, 'warning'],
    ['Suelo saturado', 'soil_moisture_pct', '>=', 90, 'warning'],
    ['Riesgo de helada', 'air_temperature_c', '<=', 4, 'critical'],
    ['Calor', 'air_temperature_c', '>=', 30, 'warning'],
    ['Aire muy seco', 'air_humidity_pct', '<', 50, 'warning'],
  ].map(([name, metric_key, operator, threshold_value, severity], index) => ({
    id: `regla-${index + 1}`,
    farm_id: 'finca-uts',
    node_id: null,
    name,
    metric_key,
    operator,
    threshold_value,
    severity,
    is_active: true,
    editable: true,
  }));
}

const RULE_FIELDS = ['threshold_value', 'severity', 'is_active'];

/**
 * `GET /alerts/rules` y `PATCH /alerts/rules/{id}` con las mismas respuestas de error que la
 * API (`datos-api.md`, «Alertas»).
 *
 * @param {{ getState: () => object, fail: (status: number, detail: string) => never }} deps
 */
export function createAlertRuleRoutes({ getState, fail }) {
  function updateRule({ params: [ruleId], body }) {
    const rule =
      getState().alertRules.find((item) => item.id === ruleId) ??
      fail(404, `No existe la regla ${ruleId}`);
    const fields = Object.keys(body ?? {});
    if (fields.length === 0 || fields.some((field) => !RULE_FIELDS.includes(field))) {
      fail(422, 'Indique el umbral, la gravedad o si la regla está activa');
    }
    if ('threshold_value' in body) {
      const variable = getVariable(rule.metric_key);
      const [low, high] = variable.range;
      if (!(body.threshold_value >= low && body.threshold_value <= high)) {
        fail(400, `El umbral de ${variable.label.toLowerCase()} va de ${low} a ${high}`);
      }
    }
    Object.assign(rule, body);
    return rule;
  }

  return [
    ['GET', /^\/alerts\/rules$/, () => getState().alertRules],
    ['PATCH', /^\/alerts\/rules\/([\w-]+)$/, updateRule],
  ];
}
