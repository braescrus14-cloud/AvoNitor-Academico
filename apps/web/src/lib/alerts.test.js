import { describe, expect, it } from 'vitest';

import {
  SEVERITY_DISPLAY,
  alertSummary,
  anomalyEvidence,
  countAlertsByNode,
  filterAlerts,
  groupAlertsByDay,
  ruleCondition,
  kindDisplay,
  ruleParts,
  severityDisplay,
} from './alerts';

describe('countAlertsByNode', () => {
  it('cuenta las alertas de cada nodo', () => {
    const alerts = [{ node_id: 'nodo-01' }, { node_id: 'nodo-02' }, { node_id: 'nodo-01' }];
    expect(countAlertsByNode(alerts)).toEqual({ 'nodo-01': 2, 'nodo-02': 1 });
  });

  it('devuelve un objeto vacío mientras no hay alertas cargadas', () => {
    expect(countAlertsByNode(undefined)).toEqual({});
  });
});

describe('severityDisplay', () => {
  it('usa la presentación de cada severidad conocida', () => {
    expect(severityDisplay('critical')).toBe(SEVERITY_DISPLAY.critical);
  });

  it('muestra como informativa una severidad desconocida en vez de fallar', () => {
    expect(severityDisplay('emergency')).toBe(SEVERITY_DISPLAY.info);
    expect(severityDisplay(undefined).tone).toBe('info');
  });
});

describe('ruleParts', () => {
  it('separa la variable, su ícono y el umbral para la tarjeta de la regla', () => {
    const rule = { metric_key: 'soil_moisture_pct', operator: '<=', threshold_value: 15 };
    expect(ruleParts(rule)).toEqual({
      label: 'Humedad del suelo',
      icon: 'sprout',
      threshold: '≤ 15 %',
    });
    expect(ruleParts({ ...rule, metric_key: 'co2_ppm' }).icon).toBe('activity');
  });
});

describe('ruleCondition', () => {
  it('escribe la variable, el operador como símbolo y el umbral con su unidad', () => {
    const rule = { metric_key: 'air_temperature_c', operator: '>=', threshold_value: 30 };
    expect(ruleCondition(rule)).toBe('Temperatura del aire ≥ 30 °C');
    expect(ruleCondition({ ...rule, operator: '<', threshold_value: 4.5 })).toBe(
      'Temperatura del aire < 4,5 °C',
    );
  });

  it('una variable desconocida se muestra con su clave', () => {
    const rule = { metric_key: 'leaf_wetness', operator: '>', threshold_value: 2 };
    expect(ruleCondition(rule)).toBe('leaf_wetness > 2');
  });
});

const alert = (fields) => ({
  id: fields.id ?? 1,
  node_id: 'nodo-01',
  kind: 'threshold',
  severity: 'warning',
  status: 'new',
  title: 'Humedad del suelo baja · nodo-01',
  description: 'El suelo está en 18 %.',
  created_at: '2026-11-22T15:00:00Z',
  ...fields,
});

describe('filterAlerts', () => {
  const alerts = [
    alert({ id: 1 }),
    alert({
      id: 2,
      node_id: 'nodo-02',
      kind: 'node_offline',
      severity: 'critical',
      title: 'nodo-02 desconectado',
    }),
    alert({ id: 3, status: 'resolved', kind: 'irrigation_failed', title: 'Riego rechazado' }),
  ];
  const ids = (items) => items.map((item) => item.id);

  it('sin filtros devuelve todas en el mismo orden', () => {
    expect(ids(filterAlerts(alerts))).toEqual([1, 2, 3]);
  });

  it('combina estado, severidad, nodo y tipo', () => {
    expect(ids(filterAlerts(alerts, { statuses: ['new', 'seen'] }))).toEqual([1, 2]);
    expect(ids(filterAlerts(alerts, { severities: ['critical'] }))).toEqual([2]);
    expect(ids(filterAlerts(alerts, { nodeId: 'nodo-01', kind: 'irrigation_failed' }))).toEqual([
      3,
    ]);
  });

  it('busca sin distinguir mayúsculas ni tildes, con todas las palabras', () => {
    expect(ids(filterAlerts(alerts, { query: 'HUMEDAD baja' }))).toEqual([1]);
    expect(ids(filterAlerts(alerts, { query: 'rechazádo' }))).toEqual([3]);
    expect(ids(filterAlerts(alerts, { query: 'nodo-02 humedad' }))).toEqual([]);
  });
});

describe('groupAlertsByDay', () => {
  it('titula hoy y ayer y ordena los días del más reciente al más viejo', () => {
    const now = Date.parse('2026-11-22T20:00:00');
    const groups = groupAlertsByDay(
      [
        alert({ id: 1, created_at: '2026-11-20T10:00:00' }),
        alert({ id: 2, created_at: '2026-11-22T09:00:00' }),
        alert({ id: 3, created_at: '2026-11-21T09:00:00' }),
        alert({ id: 4, created_at: '2026-11-22T08:00:00' }),
      ],
      now,
    );
    expect(groups.map((group) => group.label.split(' ')[0])).toEqual(['Hoy', 'Ayer', 'viernes,']);
    expect(groups[0].alerts.map((item) => item.id)).toEqual([2, 4]);
  });
});

describe('alertSummary', () => {
  it('cuenta las activas por severidad, las sin ver y las resueltas', () => {
    const summary = alertSummary([
      alert({ severity: 'critical' }),
      alert({ severity: 'critical', status: 'seen' }),
      alert({ severity: 'warning', status: 'resolved' }),
      alert({ severity: 'info' }),
    ]);
    expect(summary).toEqual({ critical: 2, warning: 0, unseen: 2, resolved: 1 });
  });
});

describe('anomalyEvidence', () => {
  it('muestra los números del detector con nombre y unidad', () => {
    expect(anomalyEvidence({ hours: 8, soil_moisture_pct: 43.2 })).toEqual([
      { label: 'Cuánto tiempo', value: '8 h' },
      { label: 'Lo que marca', value: '43,2 %' },
    ]);
    expect(anomalyEvidence({ from_pct: 40, to_pct: 72.5 })).toEqual([
      { label: 'Antes', value: '40,0 %' },
      { label: 'Después', value: '72,5 %' },
    ]);
  });

  it('sin datos no muestra nada y una clave desconocida sale con su nombre', () => {
    expect(anomalyEvidence(null)).toEqual([]);
    expect(anomalyEvidence({ ratio: 3 })).toEqual([{ label: 'ratio', value: '3' }]);
  });

  it('las alertas del modelo tienen su tipo', () => {
    expect(kindDisplay('anomaly')).toEqual({ label: 'Revisión automática', icon: 'brain' });
  });
});
