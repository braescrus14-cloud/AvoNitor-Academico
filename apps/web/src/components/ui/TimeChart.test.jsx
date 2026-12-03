import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';

import { TimeChart } from './TimeChart';

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const HOUR_MS = 3_600_000;

describe('TimeChart', () => {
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

  it('no dibuja las etiquetas del eje que no caben centradas junto a un borde', () => {
    // De 18:20 a 18:20 del día siguiente: la etiqueta de las 18:00 cae casi en el borde.
    const from = new Date(2026, 10, 20, 18, 20).getTime();
    const to = from + 24 * HOUR_MS;
    const points = [{ ts: new Date(from).toISOString(), avg: 30 }];
    act(() =>
      root.render(
        <TimeChart
          title="Humedad del suelo"
          unit="%"
          series={[{ key: 'a', label: 'nodo-01', tone: 'soil', points }]}
          from={from}
          to={to}
          at={to}
        />,
      ),
    );
    const labels = [...container.querySelectorAll('.time-chart__axis-x span')];
    const lefts = labels.map((label) => parseFloat(label.style.left));
    expect(lefts.every((left) => left >= 10 && left <= 90)).toBe(true);
    // 0:00, 6:00 y 12:00; la de las 18:00 (a 1,4 % del borde derecho) no se dibuja.
    expect(labels.length).toBe(3);
  });
});
