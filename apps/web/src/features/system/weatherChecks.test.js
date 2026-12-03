import { describe, expect, it } from 'vitest';

import { latencyBars, latencyStats, shortLatency } from './weatherChecks';

const CHECKS = [
  { at: '2026-11-22T10:00:00Z', status: 'ok', latency_ms: 400 },
  { at: '2026-11-22T09:00:00Z', status: 'error', latency_ms: null },
  { at: '2026-11-22T08:00:00Z', status: 'ok', latency_ms: 200 },
];

describe('consultas al servicio climático', () => {
  it('toma la mediana de las consultas que respondieron y cuenta las fallas', () => {
    expect(latencyStats(CHECKS)).toEqual({ medianMs: 300, maxMs: 400, failures: 1 });
  });

  it('una consulta muy lenta no arrastra la latencia típica', () => {
    const slow = [200, 300, 11000].map((ms) => ({ status: 'ok', latency_ms: ms }));
    expect(latencyStats(slow).medianMs).toBe(300);
  });

  it('escribe la latencia corta en ms o en segundos', () => {
    expect([shortLatency(480), shortLatency(11314)]).toEqual(['480 ms', '11,3 s']);
  });

  it('sin respuestas no hay latencia que mostrar', () => {
    expect(latencyStats([CHECKS[1]])).toEqual({ medianMs: null, maxMs: null, failures: 1 });
  });

  it('ordena las barras de la más vieja a la más nueva y la falla ocupa toda la altura', () => {
    expect(latencyBars(CHECKS).map((bar) => [bar.status, bar.heightPct])).toEqual([
      ['ok', 50],
      ['error', 100],
      ['ok', 100],
    ]);
  });
});
