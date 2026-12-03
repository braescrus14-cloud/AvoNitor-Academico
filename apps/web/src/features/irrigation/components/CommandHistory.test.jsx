import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { irrigationLog } from '../handWatering';
import { CommandHistory } from './CommandHistory';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const COMMAND = {
  command_id: 'c1',
  action: 'start',
  duration_s: 300,
  origin: 'manual',
  issued_at: '2026-11-25T10:00:00Z',
  status: 'completed',
  requested_by: 'Ana',
  water_volume_l: 20,
};
const hand = (id, isMine) => ({
  id,
  watered_at: '2026-11-25T12:30:00Z',
  duration_min: 15,
  water_l: null,
  notes: 'Con manguera',
  created_by: isMine ? 'Luis' : 'Marta',
  is_mine: isMine,
});

describe('CommandHistory', () => {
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

  function render(handWaterings, isAdmin, onDelete = vi.fn()) {
    act(() =>
      root.render(
        <CommandHistory
          entries={irrigationLog([COMMAND], handWaterings)}
          isAdmin={isAdmin}
          isDeleting={false}
          onDeleteHandWatering={onDelete}
        />,
      ),
    );
    return [...container.querySelectorAll('button')].filter((b) => b.textContent === 'Borrar');
  }

  it('marca el riego a mano y deja borrar solo el propio', () => {
    const onDelete = vi.fn();
    const buttons = render([hand(1, true), hand(2, false)], false, onDelete);
    expect(container.textContent).toContain('A mano, sin válvula');
    expect(container.textContent).toContain('Riego a mano de');
    expect(buttons).toHaveLength(1);
    act(() => buttons[0].click());
    expect(onDelete).toHaveBeenCalledWith(1);
  });

  it('deja al administrador borrar cualquier riego a mano', () => {
    expect(render([hand(1, true), hand(2, false)], true)).toHaveLength(2);
  });
});
