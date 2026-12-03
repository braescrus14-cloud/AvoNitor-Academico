import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { useReportDisplayedAlerts } from './useReportDisplayedAlerts';

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

function Probe({ alerts }) {
  useReportDisplayedAlerts(alerts);
  return null;
}

describe('useReportDisplayedAlerts', () => {
  let container;
  let root;
  let fetchMock;

  beforeEach(() => {
    container = document.createElement('div');
    root = createRoot(container);
    fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 204, text: async () => '' });
    vi.stubGlobal('fetch', fetchMock);
    vi.spyOn(console, 'warn').mockImplementation(() => {});
  });

  afterEach(() => {
    act(() => root.unmount());
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  const render = async (alerts) => {
    await act(async () => root.render(<Probe alerts={alerts} />));
  };
  const sentIds = (call) => JSON.parse(fetchMock.mock.calls[call][1].body).alert_ids;

  it('avisa cada alerta una sola vez, también las que ya estaban al entrar', async () => {
    await render([{ id: 'a' }, { id: 'b' }]);
    await render([{ id: 'a' }, { id: 'b' }, { id: 'c' }]);
    await render([{ id: 'c' }]);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock.mock.calls[0][0]).toContain('/alerts/displayed');
    expect([sentIds(0), sentIds(1)]).toEqual([['a', 'b'], ['c']]);
  });

  it('si el aviso falla, lo repite en la siguiente consulta', async () => {
    fetchMock.mockRejectedValueOnce(new TypeError('sin red'));
    await render([{ id: 'a' }]);
    await render([{ id: 'a' }]);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(sentIds(1)).toEqual(['a']);
    expect(console.warn).toHaveBeenCalled();
  });
});
