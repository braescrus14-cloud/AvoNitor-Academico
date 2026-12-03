import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';

import { StageLegend } from './StageLegend';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const BASE = { live: true, at: 0, moistureOn: false, rainMm: null, irrigatingNames: [] };

describe('StageLegend', () => {
  let container;
  let root;

  const render = (props) =>
    act(() =>
      root.render(
        <MemoryRouter>
          <StageLegend {...BASE} {...props} />
        </MemoryRouter>,
      ),
    );

  beforeEach(() => {
    container = document.createElement('div');
    root = createRoot(container);
  });
  afterEach(() => act(() => root.unmount()));

  it('quien puede levantar la finca tiene «Editar el terreno»', () => {
    render({ editTo: '/sistema/levantamiento' });
    const link = container.querySelector('a');
    expect(link.textContent).toContain('Editar el terreno');
    expect(link.getAttribute('href')).toBe('/sistema/levantamiento');
  });

  it('sin permiso no aparece', () => {
    render({ editTo: null });
    expect(container.querySelector('a')).toBeNull();
  });
});
