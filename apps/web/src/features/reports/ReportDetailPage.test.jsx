import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { LegacyDetailRedirect } from '@/app/LegacyDetailRedirect';
import { REPORTS_PATH, REPORT_DETAIL_PATH } from '@/app/routes';
import { apiFetch } from '@/lib/api/client';

import { ReportDetailPage } from './ReportDetailPage';

vi.mock('@/lib/api/client', async (importOriginal) => ({
  ...(await importOriginal()),
  apiFetch: vi.fn(),
}));

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const REPORT_ID = '7f1c2a9e-0000-4000-8000-000000000001';

describe('ReportDetailPage', () => {
  let container;
  let root;

  beforeEach(() => {
    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
    vi.mocked(apiFetch).mockReturnValue(new Promise(() => {}));
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
    vi.mocked(apiFetch).mockReset();
  });

  function Address() {
    return <output data-path={useLocation().pathname} />;
  }

  const render = (entry) =>
    act(() =>
      root.render(
        <QueryClientProvider client={new QueryClient()}>
          <MemoryRouter initialEntries={[entry]}>
            <Routes>
              <Route path="/reportes/:reportId" element={<LegacyDetailRedirect kind="report" />} />
              <Route path={REPORT_DETAIL_PATH} element={<ReportDetailPage />} />
              <Route path={REPORTS_PATH} element={<p>Lista de reportes</p>} />
            </Routes>
            <Address />
          </MemoryRouter>
        </QueryClientProvider>,
      ),
    );
  const address = () => container.querySelector('output').dataset.path;

  it('una dirección vieja con el identificador pide ese reporte y lo quita de la dirección', () => {
    render(`/reportes/${REPORT_ID}`);
    expect(address()).toBe('/reportes/detalle');
    expect(vi.mocked(apiFetch)).toHaveBeenCalledWith(`/reports/${REPORT_ID}`);
  });

  it('sin reporte elegido vuelve a la lista sin pedir nada a la API', () => {
    render(REPORT_DETAIL_PATH);
    expect(address()).toBe('/reportes');
    expect(container.textContent).toContain('Lista de reportes');
    expect(vi.mocked(apiFetch)).not.toHaveBeenCalled();
  });
});
