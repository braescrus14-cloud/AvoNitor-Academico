import { afterEach, describe, expect, it } from 'vitest';

import { hasSeenGuide, markGuideSeen } from './seen';
import { guideSteps } from './steps';

describe('guideSteps', () => {
  it('el agricultor no ve los pasos de Sistema; el administrador sí', () => {
    const farmer = guideSteps('farmer').map((step) => step.title);
    const admin = guideSteps('admin').map((step) => step.title);
    expect(farmer.some((title) => title.startsWith('Sistema'))).toBe(false);
    expect(admin).toEqual(expect.arrayContaining(farmer));
    expect(admin.filter((title) => !farmer.includes(title))).toEqual([
      'Sistema: fincas y agricultores',
      'Levantamiento: el terreno de la finca',
    ]);
  });

  it('un rol desconocido ve la guía del agricultor', () => {
    expect(guideSteps('otro')).toEqual(guideSteps('farmer'));
  });

  it('empieza con la bienvenida y termina diciendo cómo volver a verla', () => {
    const steps = guideSteps('farmer');
    expect(steps[0].title).toBe('Le damos la bienvenida');
    expect(steps.at(-1).text).toContain('Ver la guía');
  });
});

describe('hasSeenGuide y markGuideSeen', () => {
  afterEach(() => localStorage.clear());

  it('cada persona la ve la primera vez, aunque otra ya la haya visto en el equipo', () => {
    expect(hasSeenGuide('u-1')).toBe(false);
    markGuideSeen('u-1');
    expect(hasSeenGuide('u-1')).toBe(true);
    expect(hasSeenGuide('u-2')).toBe(false);
  });

  it('sin usuario no se muestra (no hay a quién recordarlo)', () => {
    expect(hasSeenGuide(undefined)).toBe(true);
  });

  it('con el almacenamiento bloqueado la vuelve a mostrar sin romper la app', () => {
    const original = Storage.prototype.getItem;
    Storage.prototype.getItem = () => {
      throw new Error('bloqueado');
    };
    try {
      expect(hasSeenGuide('u-1')).toBe(false);
    } finally {
      Storage.prototype.getItem = original;
    }
  });
});
