import { describe, expect, it } from 'vitest';

import {
  formatCountdown,
  formatDuration,
  formatNumber,
  formatSignedNumber,
  formatTimeAgo,
  greetingFor,
  parseDecimalInput,
} from './format';

describe('formatNumber', () => {
  it('usa coma decimal y punto de miles como en Colombia', () => {
    expect(formatNumber(38.5, 1)).toBe('38,5');
    expect(formatNumber(18250)).toBe('18.250');
  });

  it('devuelve null sin valor para no mostrar un cero falso', () => {
    expect(formatNumber(null)).toBeNull();
    expect(formatNumber(undefined, 1)).toBeNull();
  });

  it('no escribe «-0» cuando un negativo pequeño redondea a cero', () => {
    expect(formatNumber(-0.4)).toBe('0');
    expect(formatNumber(-0.04, 1)).toBe('0,0');
    expect(formatNumber(-0.6)).toBe('-1');
  });

  it('quitar el «-0» no cambia el redondeo de los medios', () => {
    // Con `toFixed` daban 0,1 · 36,0 · 0,01: el binario de 0,15 queda justo por debajo.
    expect(formatNumber(0.15, 1)).toBe('0,2');
    expect(formatNumber(36.05, 1)).toBe('36,1');
    expect(formatNumber(0.015, 2)).toBe('0,02');
  });
});

describe('formatDuration', () => {
  it.each([
    [45, '45 s'],
    [300, '5 min'],
    [3600, '1 h'],
    [5400, '1 h 30 min'],
  ])('%i s se muestra como "%s"', (seconds, expected) => {
    expect(formatDuration(seconds)).toBe(expected);
  });
});

describe('formatCountdown', () => {
  it.each([
    [299_100, '5:00'],
    [61_000, '1:01'],
    [3_725_000, '1:02:05'],
    [-500, '0:00'],
  ])('%i ms se muestra como "%s"', (ms, expected) => {
    expect(formatCountdown(ms)).toBe(expected);
  });
});

describe('greetingFor', () => {
  it('saluda según la hora local', () => {
    expect(greetingFor(new Date(2026, 9, 7, 6))).toBe('Buenos días');
    expect(greetingFor(new Date(2026, 9, 7, 15))).toBe('Buenas tardes');
    expect(greetingFor(new Date(2026, 9, 7, 22))).toBe('Buenas noches');
  });
});

describe('formatTimeAgo', () => {
  const now = Date.parse('2026-10-07T14:30:00Z');

  it.each([
    ['2026-10-07T14:29:58Z', 'ahora'],
    ['2026-10-07T14:29:48Z', 'hace 12 s'],
    ['2026-10-07T14:27:00Z', 'hace 3 min'],
    ['2026-10-07T12:10:00Z', 'hace 2 h'],
  ])('%s se muestra como "%s"', (iso, expected) => {
    expect(formatTimeAgo(iso, now)).toBe(expected);
  });

  it('no muestra tiempos negativos si el reloj del nodo va adelantado', () => {
    expect(formatTimeAgo('2026-10-07T14:30:09Z', now)).toBe('ahora');
  });
});

describe('formatSignedNumber', () => {
  it('escribe el signo para que el cambio se lea sin color', () => {
    expect(formatSignedNumber(0.34, 1)).toBe('+0,3');
    expect(formatSignedNumber(-1.25, 1)).toBe('−1,3');
  });

  it('no muestra "+0" ni "−0" cuando el cambio redondea a cero', () => {
    expect(formatSignedNumber(-0.04, 1)).toBe('0,0');
  });
});

describe('parseDecimalInput', () => {
  it('acepta coma o punto decimal y el signo', () => {
    expect(parseDecimalInput('7,1193')).toBe(7.1193);
    expect(parseDecimalInput(' -73.12 ')).toBe(-73.12);
  });

  it('devuelve null si está vacío y NaN si no es un número', () => {
    expect(parseDecimalInput('  ')).toBeNull();
    expect(parseDecimalInput('7,1,2')).toBeNaN();
    expect(parseDecimalInput('7e3')).toBeNaN();
  });
});
