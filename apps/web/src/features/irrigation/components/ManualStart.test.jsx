import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { ManualStart } from './ManualStart';

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

describe('ManualStart', () => {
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

  async function openConfirmation(rain, onStart = vi.fn()) {
    act(() =>
      root.render(
        <ManualStart
          maxDurationS={3600}
          disabled={false}
          isPending={false}
          onStart={onStart}
          rain={rain}
        />,
      ),
    );
    const regar = [...container.querySelectorAll('button')].find((button) =>
      button.textContent.startsWith('Regar'),
    );
    act(() => regar.click());
    // AnimatePresence monta la confirmación cuando termina de salir el botón (0,2 s).
    await act(() => new Promise((resolve) => setTimeout(resolve, 500)));
    return container.querySelector('[role="alertdialog"]');
  }

  it('si la lluvia vetaría el riego automático lo avisa, pero deja confirmar', async () => {
    const onStart = vi.fn();
    const dialog = await openConfirmation({ probabilityPct: 82, blocks: true }, onStart);
    expect(dialog.textContent).toContain('Probabilidad de lluvia de 82 %');
    const confirm = [...dialog.querySelectorAll('button')].find(
      (button) => button.textContent === 'Confirmar riego',
    );
    expect(confirm.disabled).toBe(false);
    act(() => confirm.click());
    expect(onStart).toHaveBeenCalledWith(300);
  });

  it('sin veto de lluvia no muestra el aviso', async () => {
    const dialog = await openConfirmation({ probabilityPct: 65, blocks: false });
    expect(dialog.textContent).toContain('se apagará sola');
    expect(dialog.textContent).not.toContain('Probabilidad de lluvia');
  });
});
