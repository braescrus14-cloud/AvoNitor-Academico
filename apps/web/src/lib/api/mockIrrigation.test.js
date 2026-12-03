import { beforeEach, describe, expect, it } from 'vitest';

import { createMockState, waterFor } from './mockData';
import { expireFinishedIrrigation, startIrrigation, stopIrrigation } from './mockIrrigation';

const NOW = new Date('2026-10-07T14:30:00Z');
const NODE = 'nodo-01';
const DURATION_S = 600;
const after = (seconds) => new Date(NOW.getTime() + seconds * 1000);

describe('mockIrrigation', () => {
  let state;

  beforeEach(() => {
    state = createMockState(NOW);
  });

  const start = (origin = 'manual') =>
    startIrrigation(state, NODE, { durationS: DURATION_S, origin, requestedBy: 'Ana' }, NOW);

  it('un apagado manual antes de tiempo cuenta solo el agua que corrió', () => {
    const command = start();
    stopIrrigation(state, NODE, 'Ana', after(120));

    expect(command.status).toBe('completed');
    expect(command.water_volume_l).toBe(waterFor(120));
    expect(state.irrigationSettings[NODE].active_command).toBeNull();
  });

  it('la salvaguarda cierra la válvula en ends_at aunque se revise mucho después', () => {
    const command = start();
    expireFinishedIrrigation(state, after(DURATION_S * 5));

    expect(state.irrigationSettings[NODE].active_command).toBeNull();
    expect(command.water_volume_l).toBe(waterFor(DURATION_S));
  });

  it('no cierra la válvula antes de cumplir duration_s', () => {
    start();
    expireFinishedIrrigation(state, after(DURATION_S - 1));
    expect(state.irrigationSettings[NODE].active_command).not.toBeNull();
  });

  it('avisa con una alerta informativa al terminar un riego automático, no uno manual', () => {
    const alertsBefore = state.alerts.length;
    start('manual');
    expireFinishedIrrigation(state, after(DURATION_S));
    expect(state.alerts).toHaveLength(alertsBefore);

    startIrrigation(
      state,
      NODE,
      { durationS: DURATION_S, origin: 'automatic', requestedBy: null },
      after(DURATION_S),
    );
    expireFinishedIrrigation(state, after(DURATION_S * 2));
    expect(state.alerts).toHaveLength(alertsBefore + 1);
    expect(state.alerts.at(-1)).toMatchObject({ severity: 'info', node_id: NODE });
  });

  it('apagar sin riego en curso no suma agua', () => {
    const waterBefore = state.irrigationSettings[NODE].water_today_l;
    stopIrrigation(state, NODE, 'Ana', NOW);
    expect(state.irrigationSettings[NODE].water_today_l).toBe(waterBefore);
  });
});
