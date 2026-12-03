import { describe, expect, it } from 'vitest';

import { formatState, formatVariableValue, getVariable, toDisplayNumber } from './variables';

const LIGHT = getVariable('light_detected');
const SOIL = getVariable('soil_moisture_pct');

describe('variables', () => {
  it('usa la luz de telemetry.v2 y no la de lux de v1', () => {
    expect(LIGHT).toBeDefined();
    expect(getVariable('illuminance_lux')).toBeUndefined();
  });

  it('muestra la lectura en vivo de la luz como un estado, no como un número', () => {
    expect(formatVariableValue(LIGHT, true)).toBe('Iluminado');
    expect(formatVariableValue(LIGHT, false)).toBe('Oscuro');
    expect(formatState(SOIL, 38.5)).toBeNull();
  });

  it('muestra la fracción agregada de la luz como % del tiempo con luz', () => {
    expect(formatVariableValue(LIGHT, 0.625)).toBe('63 % con luz');
    expect(toDisplayNumber(LIGHT, 1)).toBe(100);
    expect(toDisplayNumber(LIGHT, false)).toBe(0);
  });

  it('en celdas angostas usa la unidad corta, si la variable la tiene', () => {
    expect(formatVariableValue(LIGHT, 1, { short: true })).toBe('100 %');
    expect(formatVariableValue(SOIL, 38.5, { short: true })).toBe(formatVariableValue(SOIL, 38.5));
  });

  it('deja igual las variables numéricas y no inventa un valor si falta', () => {
    expect(toDisplayNumber(SOIL, 38.5)).toBe(38.5);
    expect(formatVariableValue(LIGHT, null)).toBeNull();
    expect(formatVariableValue(SOIL, undefined)).toBeNull();
  });
});
