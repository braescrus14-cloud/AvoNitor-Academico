import { describe, expect, it } from 'vitest';

import { buildSparkline } from './sparkline';

const BOX = { width: 100, height: 40, padding: 0 };

describe('buildSparkline', () => {
  it('ubica el mínimo abajo y el máximo arriba, de izquierda a derecha', () => {
    const { line, last } = buildSparkline([10, 20], BOX);
    expect(line).toBe('M0 40 L100 0');
    expect(last).toEqual({ x: 100, y: 0 });
  });

  it('dibuja una serie plana en la mitad', () => {
    expect(buildSparkline([5, 5, 5], BOX).line).toBe('M0 20 L50 20 L100 20');
  });

  it('salta los huecos del sensor sin mover el resto de puntos', () => {
    expect(buildSparkline([10, null, 20], BOX).line).toBe('M0 40 L100 0');
  });

  it('no dibuja nada con menos de dos valores', () => {
    expect(buildSparkline([null, 7], BOX)).toBeNull();
  });
});
