import { describe, expect, it } from 'vitest';

import { buildActivity } from './activity';

const alert = { id: 1, node_id: 'nodo-01', severity: 'critical', title: 'Nodo caído' };
const command = {
  command_id: 'c-1',
  node_id: 'nodo-01',
  action: 'start',
  duration_s: 600,
  origin: 'automatic',
  requested_by: null,
};
const run = { id: 7, node_id: 'nodo-02', irrigation_recommended: false, trigger: 'manual' };

describe('buildActivity', () => {
  it('mezcla alertas, riegos y análisis con lo más reciente primero', () => {
    const events = buildActivity({
      alerts: [{ ...alert, created_at: '2026-10-07T10:00:00Z' }],
      commands: [{ ...command, issued_at: '2026-10-07T12:00:00Z' }],
      runs: [{ ...run, created_at: '2026-10-07T11:00:00Z' }],
      nodeNames: { 'nodo-01': 'Nodo 01', 'nodo-02': 'Nodo 02' },
    });

    expect(events.map((event) => event.key)).toEqual(['command-c-1', 'run-7', 'alert-1']);
    expect(events[0].title).toBe('Riego de 10 min en Nodo 01');
    expect(events[1].title).toBe('Sin riego recomendado para Nodo 02');
    expect(events.map((event) => [event.kind, event.nodeId])).toEqual([
      ['irrigation', 'nodo-01'],
      ['analysis', 'nodo-02'],
      ['alert', 'nodo-01'],
    ]);
  });

  it('dice cuando un riego fue rechazado, para no confundirlo con uno que corrió', () => {
    const [event] = buildActivity({
      commands: [{ ...command, status: 'rejected', issued_at: '2026-10-07T12:00:00Z' }],
    });
    expect(event.tone).toBe('warning');
    expect(event.detail).toContain('Rechazado');
  });

  it('se queda con los últimos eventos para no alargar el panel', () => {
    const runs = Array.from({ length: 12 }, (_, index) => ({
      ...run,
      id: index,
      created_at: new Date(Date.UTC(2026, 9, 7, index)).toISOString(),
    }));
    const events = buildActivity({ runs, limit: 5 });
    expect(events).toHaveLength(5);
    expect(events[0].key).toBe('run-11');
  });

  it('no repite el análisis programado que no cambió la recomendación', () => {
    const at = (hour) => new Date(Date.UTC(2026, 9, 7, hour)).toISOString();
    const scheduled = { ...run, trigger: 'automatic' };
    const runs = [
      { ...scheduled, id: 1, created_at: at(1) },
      { ...scheduled, id: 2, created_at: at(2) },
      { ...scheduled, id: 3, created_at: at(3), irrigation_recommended: true },
      { ...scheduled, id: 4, created_at: at(4), irrigation_recommended: true },
      { ...scheduled, id: 5, created_at: at(5), trigger: 'manual', irrigation_recommended: true },
      { ...scheduled, id: 6, created_at: at(6) },
      { ...scheduled, id: 7, node_id: 'nodo-01', created_at: at(7) },
    ];
    const events = buildActivity({ runs, limit: Infinity });
    // 1: primero de nodo-02; 3: pasa a recomendar; 5: a demanda; 6: deja de recomendar;
    // 7: primero de nodo-01. Los programados 2 y 4 no cambian nada.
    expect(events.map((event) => event.key)).toEqual(['run-7', 'run-6', 'run-5', 'run-3', 'run-1']);
  });
});
