import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { FirstUseGuide } from './FirstUseGuide';
import { guideSteps } from './steps';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

describe('FirstUseGuide', () => {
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

  const button = (text) =>
    [...container.querySelectorAll('button')].find((item) => item.textContent.trim() === text);
  const title = () => container.querySelector('#guide-title').textContent;

  it('avanza y retrocede paso a paso y termina con «Empezar»', () => {
    const onClose = vi.fn();
    const steps = guideSteps('farmer');
    act(() => root.render(<FirstUseGuide role="farmer" onClose={onClose} />));

    expect(container.textContent).toContain(`Paso 1 de ${steps.length}`);
    expect(button('Atrás')).toBeUndefined();
    act(() => button('Siguiente').click());
    expect(title()).toBe(steps[1].title);
    act(() => button('Atrás').click());
    expect(title()).toBe(steps[0].title);

    for (let step = 1; step < steps.length; step += 1) act(() => button('Siguiente').click());
    expect(button('Saltar la guía')).toBeUndefined();
    act(() => button('Empezar').click());
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('se puede saltar desde el primer paso o cerrar con Escape', () => {
    const onClose = vi.fn();
    act(() => root.render(<FirstUseGuide role="admin" onClose={onClose} />));
    expect(container.querySelector('[role="dialog"]').getAttribute('aria-modal')).toBe('true');
    act(() => button('Saltar la guía').click());
    act(() => document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })));
    expect(onClose).toHaveBeenCalledTimes(2);
  });

  it('Tab no sale de la guía y la página de atrás no se desplaza mientras está abierta', () => {
    const outside = document.createElement('button');
    document.body.append(outside);
    act(() => root.render(<FirstUseGuide role="farmer" onClose={vi.fn()} />));
    expect(document.body.style.overflow).toBe('hidden');
    const tab = (shiftKey = false) =>
      act(() =>
        document.dispatchEvent(
          new KeyboardEvent('keydown', { key: 'Tab', shiftKey, cancelable: true }),
        ),
      );
    // El foco empieza en «Siguiente»; el último botón es «Saltar la guía».
    button('Saltar la guía').focus();
    tab();
    expect(document.activeElement).toBe(button('Siguiente'));
    tab(true);
    expect(document.activeElement).toBe(button('Saltar la guía'));
    outside.focus();
    tab();
    expect(container.contains(document.activeElement)).toBe(true);
    act(() => root.render(null));
    expect(document.body.style.overflow).toBe('');
    outside.remove();
  });
});
