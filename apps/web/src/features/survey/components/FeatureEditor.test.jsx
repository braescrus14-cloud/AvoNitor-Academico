import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { FeatureEditor } from './FeatureEditor';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const SQUARE = {
  kind: 'plot',
  name: 'Contorno',
  geometry: {
    type: 'Polygon',
    coordinates: [
      [
        [-73.05, 7.08],
        [-73.049, 7.08],
        [-73.049, 7.081],
        [-73.05, 7.081],
        [-73.05, 7.08],
      ],
    ],
  },
  properties: {},
};

const ROW = {
  kind: 'tree_row',
  name: null,
  geometry: {
    type: 'LineString',
    coordinates: [
      [-73.05, 7.08],
      [-73.049, 7.08],
    ],
  },
  properties: { spacing_m: 7, variety: 'Hass' },
};

describe('FeatureEditor', () => {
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

  function render(feature) {
    const props = { onSave: vi.fn(), onPreview: vi.fn() };
    act(() =>
      root.render(
        <FeatureEditor feature={feature} onCancel={vi.fn()} isPending={false} {...props} />,
      ),
    );
    return props;
  }

  // React lee el valor con el setter nativo, no con la propiedad asignada.
  function type(input, value) {
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
    act(() => {
      setter.call(input, value);
      input.dispatchEvent(new Event('input', { bubbles: true }));
    });
  }

  const input = (label) => container.querySelector(`[aria-label="${label}"]`);
  const submit = () => container.querySelector('button[type="submit"]');
  const field = (label) =>
    [...container.querySelectorAll('.field')]
      .find((item) => item.querySelector('.field__label').textContent === label)
      .querySelector('input');

  it('muestra un renglón por esquina y envía el polígono corregido y cerrado', () => {
    const { onSave, onPreview } = render(SQUARE);
    expect(container.querySelectorAll('.feature-editor__points li')).toHaveLength(4);
    expect(submit().disabled).toBe(true);
    type(input('Latitud del punto 3'), '7,0812');
    expect(onPreview).toHaveBeenLastCalledWith(
      expect.arrayContaining([{ lat: 7.0812, lon: -73.049, accuracy_m: null }]),
    );
    act(() => submit().click());
    const ring = onSave.mock.calls[0][0].geometry.coordinates[0];
    expect(ring).toHaveLength(5);
    expect(ring[2]).toEqual([-73.049, 7.0812]);
    expect(ring[4]).toEqual(ring[0]);
    expect(onSave.mock.calls[0][0]).not.toHaveProperty('name');
  });

  it('no deja guardar con una coordenada inválida ni con menos de tres esquinas', () => {
    render(SQUARE);
    type(input('Longitud del punto 1'), '-200');
    expect(container.textContent).toContain('Revise las coordenadas marcadas.');
    expect(submit().disabled).toBe(true);
    type(input('Longitud del punto 1'), '-73,05');
    act(() => input('Quitar el punto 4').click());
    expect(submit().disabled).toBe(false);
    act(() => input('Quitar el punto 3').click());
    expect(submit().disabled).toBe(true);
  });

  it('cambia la distancia entre árboles sin perder las demás propiedades', () => {
    const { onSave } = render(ROW);
    type(field('Entre árboles (m)'), '6,5');
    type(field('Nombre'), ' Hilera 3 ');
    act(() => submit().click());
    expect(onSave).toHaveBeenCalledWith({
      name: 'Hilera 3',
      properties: { variety: 'Hass', spacing_m: 6.5 },
    });
  });
});
