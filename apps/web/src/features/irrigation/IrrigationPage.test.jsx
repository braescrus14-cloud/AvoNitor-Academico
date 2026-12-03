import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { IrrigationPage } from './IrrigationPage';

const state = vi.hoisted(() => ({
  selected: null,
  pumps: [],
  selectNode: null,
  statusOf: null,
  loaded: false,
}));
const idle = { mutate: () => {}, isPending: false };

vi.mock('@/hooks/useConsole', () => ({
  useConsole: () => ({ selectedNodeId: state.selected, selectNode: state.selectNode }),
}));
vi.mock('@/hooks/useFarmTimeline', () => ({
  useFarmTimeline: () => ({
    nodes: ['a', 'b', 'c'].map((id) => ({ node_id: id, name: `Nodo ${id}`, lot: 'Lote' })),
    commands: [],
    isLoading: false,
  }),
}));
vi.mock('@/hooks/useLatestRecommendations', () => ({
  useLatestRecommendations: () => ({ data: [] }),
}));
vi.mock('@/lib/consoleCharts', () => ({
  soilChart: () => ({}),
  valveChart: () => ({}),
  waterChart: () => ({}),
}));
vi.mock('@/components/ui/TrendCard', () => ({ TrendCard: () => null }));
vi.mock('@/lib/auth/session', async (original) => ({
  ...(await original()),
  getSession: () => ({ user: { role: 'admin' } }),
}));
vi.mock('./components/ModelDecisionCard', () => ({ ModelDecisionCard: () => null }));
vi.mock('./components/ValveCard', () => ({ ValveCard: () => null }));
vi.mock('./components/WaterCard', () => ({ WaterCard: () => null }));
// Los botones de la administración van al pie de la tarjeta de la bomba (`footer`).
vi.mock('./components/PumpPanel', () => ({ PumpPanel: ({ footer }) => footer ?? null }));
vi.mock('./components/WaterHistory', () => ({ WaterHistory: () => null }));
vi.mock('./components/PumpForm', () => ({
  PumpForm: ({ pump }) => <p>Formulario de {pump?.id ?? 'alta'}</p>,
}));
vi.mock('./api', () => ({
  usePumps: () => ({ data: state.pumps, isSuccess: true }),
  useIrrigationStatus: (id) => {
    state.statusOf = id;
    return state.loaded ? { isSuccess: true, data: {} } : { isPending: true };
  },
  useIrrigationCommands: () => ({ isPending: true }),
  useHandWaterings: () => ({ isPending: true }),
  useDeleteHandWatering: () => idle,
  useSendIrrigationCommand: () => idle,
  useUpdateIrrigationSettings: () => idle,
}));

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

describe('IrrigationPage con bombas', () => {
  let container;
  let root;
  const render = () => act(() => root.render(<IrrigationPage />));

  beforeEach(() => {
    state.selected = null;
    state.loaded = false;
    state.selectNode = vi.fn();
    state.pumps = [{ id: 'p1', name: 'Pozo', node_ids: ['a'] }];
    container = document.createElement('div');
    root = createRoot(container);
  });
  afterEach(() => act(() => root.unmount()));

  it('un nodo sin bomba se puede elegir: su válvula se tiene que poder apagar', () => {
    state.selected = 'c';
    render();
    expect(state.statusOf).toBe('c');
    expect(container.textContent).toContain('Nodo c');
  });

  it('con una bomba, el selector sigue ofreciendo los nodos que no tienen', () => {
    render();
    expect(container.textContent).toContain('Nodo b');
    expect(container.textContent).toContain('Nodo c');
  });

  it('elegir otra bomba lleva a un nodo suyo', () => {
    state.selected = 'a';
    state.pumps.push({ id: 'p2', name: 'Tanque', node_ids: ['b'] });
    render();
    expect(container.textContent).not.toContain('Nodo b');
    const option = [...container.querySelectorAll('button, label, input')].find((element) =>
      element.textContent.includes('Tanque'),
    );
    act(() => option.click());
    expect(state.selectNode).toHaveBeenCalledWith('b', { focus: false });
  });

  const press = (text) =>
    act(() =>
      [...container.querySelectorAll('button')]
        .find((element) => element.textContent.includes(text))
        .click(),
    );

  it('lo editado es la bomba que se abrió, aunque se elija otro nodo', () => {
    state.loaded = true;
    state.selected = 'a';
    state.pumps.push({ id: 'p2', name: 'Tanque', node_ids: ['b'] });
    render();
    press('Cambiar bomba');
    state.selected = 'b';
    render();
    expect(container.textContent).toContain('Formulario de p1');
    // Un nodo sin bomba tumbaba la pantalla (`nodePump.name`).
    state.selected = 'c';
    render();
    expect(container.textContent).toContain('Formulario de p1');
  });

  it('una bomba sin nodos también se puede cambiar', () => {
    state.loaded = true;
    state.pumps.push({ id: 'p3', name: 'Reserva', node_ids: [] });
    render();
    press('Cambiar Reserva');
    expect(container.textContent).toContain('Formulario de p3');
  });
});
