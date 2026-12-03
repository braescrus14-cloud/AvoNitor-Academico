import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { GpsPanel } from './GpsPanel';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

describe('GpsPanel', () => {
  let container;
  let root;

  beforeEach(() => {
    container = document.createElement('div');
    root = createRoot(container);
  });

  afterEach(() => act(() => root.unmount()));

  const render = (accuracy, onMark) =>
    act(() =>
      root.render(
        <GpsPanel
          status="ok"
          average={{ lon: -73.05, lat: 7.08, accuracy_m: accuracy }}
          sampleCount={4}
          onStart={vi.fn()}
          onMark={onMark}
        />,
      ),
    );
  const markButton = () => container.querySelector('button');

  it('con buena señal marca de una vez', () => {
    const onMark = vi.fn();
    render(4, onMark);
    act(() => markButton().click());
    expect(onMark).toHaveBeenCalledTimes(1);
  });

  it('con la señal peor que 10 m pide confirmar antes de marcar', () => {
    const onMark = vi.fn();
    render(18, onMark);
    act(() => markButton().click());
    expect(onMark).not.toHaveBeenCalled();
    expect(container.textContent).toContain('La precisión es peor que 10 m');
    expect(markButton().textContent).toBe('Marcar igual');
    act(() => markButton().click());
    expect(onMark).toHaveBeenCalledTimes(1);
  });

  it('si la señal mejora mientras confirma, deja de preguntar', () => {
    const onMark = vi.fn();
    render(18, onMark);
    act(() => markButton().click());
    render(6, onMark);
    expect(container.textContent).not.toContain('peor que 10 m');
    expect(markButton().textContent).toBe('Marcar punto');
  });
});
