import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { AlertFeedback } from './AlertFeedback';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const ALERT = {
  id: '5b0c2f4e-8d1a-4f39-9a57-2c1e7d6b3f10',
  kind: 'anomaly',
  check_key: 'soil_stuck',
  model_version: 'quality-0.1.0',
  evidence: { hours: 8, soil_moisture_pct: 43.2 },
  feedback: null,
  feedback_at: null,
};

describe('AlertFeedback', () => {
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

  const render = (alert, onAnswer = vi.fn(), isSaving = false) => {
    act(() => root.render(<AlertFeedback alert={alert} isSaving={isSaving} onAnswer={onAnswer} />));
    return onAnswer;
  };
  const button = (text) =>
    [...container.querySelectorAll('button')].find((item) => item.textContent.includes(text));

  it('dice en palabras sencillas qué notó y en qué números se basó', () => {
    render(ALERT);
    const text = container.textContent;
    expect(text).toContain('La sonda del suelo parece trabada');
    expect(text).toContain('8 h');
    expect(text).toContain('43,2 %');
    expect(text).toContain('¿Acertó este aviso?');
    expect(text).toContain('Si regaron a mano');
    // La versión queda como dato al pie, no en el mensaje principal.
    expect(container.querySelector('.alert-model__source').textContent).not.toContain('quality');
    expect(text).toContain('quality-0.1.0');
  });

  it('responde que sí o que no', () => {
    const onAnswer = render(ALERT);
    act(() => button('No, todo estaba bien').click());
    act(() => button('Sí, había un problema').click());
    expect(onAnswer.mock.calls).toEqual([[false], [true]]);
  });

  it('muestra la respuesta guardada y no deja responder mientras se guarda', () => {
    render({ ...ALERT, feedback: false, feedback_at: '2026-11-23T15:00:00Z' }, vi.fn(), true);
    expect(button('No, todo estaba bien').getAttribute('aria-pressed')).toBe('true');
    expect(button('Sí, había un problema').getAttribute('aria-pressed')).toBe('false');
    expect(button('Sí, había un problema').disabled).toBe(true);
    expect(container.textContent).toContain('No ·');
  });
});
