import { describe, expect, it } from 'vitest';

import { startNotice, stopNotice } from './commandNotices';

describe('avisos de las órdenes de riego', () => {
  it('no dan la válvula por abierta o cerrada antes de que el nodo confirme', () => {
    const start = startNotice('2026-11-21T18:00:00Z');
    const stop = stopNotice();
    for (const notice of [start, stop]) {
      expect(notice.title).toMatch(/enviad/i);
      expect(notice.description).toMatch(/cuando el nodo lo confirme/);
    }
    expect(stop.title).not.toMatch(/cerrada/i);
    expect(start.title).not.toMatch(/encendido/i);
  });
});
