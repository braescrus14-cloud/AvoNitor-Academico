import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';

import { getVariable } from '@/lib/variables';

import { LiveHistoryChart } from './LiveHistoryChart';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const SOIL = getVariable('soil_moisture_pct');
// Un hueco de 2 h 15 min: el nodo estuvo apagado y no hay lectura de hace 5 min.
const READINGS = [
  { seq: 1, ts: '2026-11-21T18:46:00Z', soil_moisture_pct: 20.1 },
  { seq: 2, ts: '2026-11-21T21:01:00Z', soil_moisture_pct: 55 },
];

describe('LiveHistoryChart', () => {
  let container;
  let root;

  beforeEach(() => {
    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
  });

  it('no promete «5 min» cuando el cambio es de otro lapso', () => {
    act(() => root.render(<LiveHistoryChart readings={READINGS} variable={SOIL} />));
    expect(container.textContent).not.toContain('Cambio en 5 min');
    expect(container.textContent).toContain('Cambio reciente');
  });

  it('el pie no termina con doble punto después de «p. m.»', () => {
    act(() => root.render(<LiveHistoryChart readings={READINGS} variable={SOIL} />));
    const footer = [...container.querySelectorAll('p.muted')].at(-1).textContent;
    expect(footer).toMatch(/^Ventana hasta /);
    expect(footer).not.toMatch(/\.\.$/);
  });
});
