import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { AlertRuleRow } from './AlertRuleRow';

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const RULE = {
  id: 'regla-1',
  name: 'Suelo seco',
  metric_key: 'soil_moisture_pct',
  operator: '<=',
  threshold_value: 45,
  severity: 'warning',
  is_active: true,
  editable: true,
};

describe('AlertRuleRow', () => {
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

  function render(rule, onSave = vi.fn()) {
    act(() => root.render(<AlertRuleRow rule={rule} onSave={onSave} isSaving={false} />));
    return onSave;
  }

  const button = (text) =>
    [...container.querySelectorAll('button')].find((item) => item.textContent.trim() === text);
  const click = (element) => act(() => element.click());

  function typeThreshold(value) {
    const input = container.querySelector('input');
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
    act(() => {
      setter.call(input, value);
      input.dispatchEvent(new Event('input', { bubbles: true }));
    });
  }

  it('muestra la condición y la gravedad de la regla', () => {
    render(RULE);
    expect(container.textContent).toContain('Humedad del suelo ≤ 45 %');
    expect(container.textContent).toContain('Advertencia');
  });

  it('sin permiso de la API no ofrece ajustarla', () => {
    render({ ...RULE, editable: false });
    expect(button('Ajustar')).toBeUndefined();
  });

  it('envía solo lo que cambió, con coma decimal, y no deja guardar sin cambios', () => {
    const onSave = render(RULE);
    click(button('Ajustar'));
    expect(button('Guardar').disabled).toBe(true);
    typeThreshold('38,5');
    click(button('Crítica'));
    click(button('Guardar'));
    expect(onSave.mock.calls[0][0]).toEqual({ threshold_value: 38.5, severity: 'critical' });
  });

  it('no deja guardar un umbral que no es número', () => {
    render(RULE);
    click(button('Ajustar'));
    typeThreshold('abc');
    expect(button('Guardar').disabled).toBe(true);
    expect(container.textContent).toContain('Escriba un número');
  });
});
