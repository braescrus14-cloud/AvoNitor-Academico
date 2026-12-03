import { describe, expect, it } from 'vitest';

import { attentionStatus, connectionStatus, irrigationStatus } from './farmStatus';

describe('attentionStatus', () => {
  it('sin alertas nuevas dice que no hay nada pendiente', () => {
    expect(attentionStatus([])).toMatchObject({ tone: 'ok', title: 'Sin alertas nuevas' });
  });

  it('cuenta las alertas y pone al frente la más grave, con su tono', () => {
    const alerts = [
      { severity: 'critical', title: 'Riesgo de helada en nodo-01' },
      { severity: 'warning', title: 'Suelo seco en nodo-01' },
    ];
    expect(attentionStatus(alerts)).toMatchObject({
      tone: 'danger',
      title: '2 alertas nuevas',
      detail: 'Riesgo de helada en nodo-01',
    });
  });
});

describe('sin saber no se pinta verde', () => {
  it('si las alertas no han llegado no dice que no hay pendientes', () => {
    expect(attentionStatus(undefined)).toMatchObject({ tone: 'off' });
  });

  it('si no se pudo consultar el modelo no dice que no hace falta regar', () => {
    const reason = 'No hay un modelo registrado';
    const status = irrigationStatus({
      irrigating: [],
      names: {},
      liters: 0,
      recommendations: [
        { node_id: 'nodo-01', irrigation_recommended: false, model_version: null, reason },
      ],
    });
    expect(status).toMatchObject({ tone: 'off', title: 'Sin recomendación', detail: reason });
  });
});

describe('irrigationStatus', () => {
  const names = { 'nodo-01': 'Nodo 1', 'nodo-02': 'Nodo 2' };
  const recommendation = (nodeId, recommended) => ({
    node_id: nodeId,
    irrigation_recommended: recommended,
  });

  it('lo que se está regando va primero', () => {
    const status = irrigationStatus({
      irrigating: ['Nodo 1'],
      recommendations: [recommendation('nodo-02', true)],
      names,
      liters: 12.4,
    });
    expect(status).toMatchObject({ tone: 'info', title: 'Regando Nodo 1' });
    expect(status.detail).toBe('12 L aplicados en la ventana.');
  });

  it('nombra el nodo que necesita riego, o cuenta si son varios', () => {
    const one = irrigationStatus({
      irrigating: [],
      recommendations: [recommendation('nodo-01', true), recommendation('nodo-02', false)],
      names,
      liters: 0,
    });
    expect(one).toMatchObject({ tone: 'warning', title: 'Nodo 1 necesita riego' });
    const both = irrigationStatus({
      irrigating: [],
      recommendations: [recommendation('nodo-01', true), recommendation('nodo-02', true)],
      names,
      liters: 0,
    });
    expect(both.title).toBe('2 nodos necesitan riego');
  });

  it('distingue «no hace falta» de «aún no hay recomendación»', () => {
    const quiet = { irrigating: [], names, liters: 0 };
    expect(irrigationStatus({ ...quiet, recommendations: [] }).tone).toBe('off');
    expect(
      irrigationStatus({ ...quiet, recommendations: [recommendation('nodo-01', false)] }),
    ).toMatchObject({ tone: 'ok', title: 'No hace falta regar' });
  });
});

describe('connectionStatus', () => {
  it('todos en línea, algunos fuera o ninguno', () => {
    const up = { name: 'nodo-01', online: true };
    const down = { name: 'nodo-02', online: false };
    expect(connectionStatus([up]).tone).toBe('ok');
    expect(connectionStatus([up, down])).toMatchObject({
      tone: 'warning',
      title: '1 de 2 nodos en línea',
      detail: 'Sin conexión: nodo-02.',
    });
    expect(connectionStatus([down]).tone).toBe('danger');
    expect(connectionStatus([]).title).toBe('Sin nodos');
  });
});
