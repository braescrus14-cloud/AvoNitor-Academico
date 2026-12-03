import { afterEach, describe, expect, it, vi } from 'vitest';

import { getSelectedFarmId, selectFarm, subscribeSelectedFarm, withFarm } from './currentFarm';

describe('withFarm', () => {
  it('agrega farm_id con el separador que corresponde', () => {
    expect(withFarm('/devices', 'finca-uts')).toBe('/devices?farm_id=finca-uts');
    expect(withFarm('/alerts?status=new', 'finca-uts')).toBe(
      '/alerts?status=new&farm_id=finca-uts',
    );
  });

  it('sin finca deja la ruta igual', () => {
    expect(withFarm('/devices', undefined)).toBe('/devices');
  });
});

describe('selectFarm', () => {
  afterEach(() => vi.restoreAllMocks());

  it('recuerda la finca y avisa a quien escucha', () => {
    const listener = vi.fn();
    const unsubscribe = subscribeSelectedFarm(listener);
    selectFarm('finca-norte');
    unsubscribe();
    selectFarm('finca-uts');
    expect(listener).toHaveBeenCalledTimes(1);
    expect(getSelectedFarmId()).toBe('finca-uts');
    expect(localStorage.getItem('avonitor.currentFarm')).toBe('finca-uts');
  });

  it('sigue funcionando si el navegador no deja guardar', () => {
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('bloqueado');
    });
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
    selectFarm('finca-norte');
    expect(getSelectedFarmId()).toBe('finca-norte');
    expect(warn).toHaveBeenCalled();
  });
});
