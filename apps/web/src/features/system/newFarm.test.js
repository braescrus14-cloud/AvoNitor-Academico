import { describe, expect, it } from 'vitest';

import { assignableFarmers, farmAssignments } from './newFarm';

const USERS = [
  { id: 1, role: 'admin', status: 'active' },
  { id: 2, role: 'farmer', status: 'active', farm_ids: ['finca-uts'] },
  { id: 3, role: 'farmer', status: 'invited', farm_ids: ['finca-uts', 'finca-sur'] },
  { id: 4, role: 'farmer', status: 'disabled', farm_ids: ['finca-uts'] },
];

describe('assignableFarmers', () => {
  it('ofrece solo agricultores que no están deshabilitados', () => {
    expect(assignableFarmers(USERS).map((user) => user.id)).toEqual([2, 3]);
  });
});

describe('farmAssignments', () => {
  it('suma la finca nueva a las que ya tenía cada agricultor elegido', () => {
    expect(farmAssignments(USERS, [2], 'finca-norte')).toEqual([
      { userId: 2, farmIds: ['finca-uts', 'finca-norte'] },
    ]);
  });

  it('no repite una finca que el agricultor ya tenía', () => {
    expect(farmAssignments(USERS, [3], 'finca-sur')).toEqual([
      { userId: 3, farmIds: ['finca-uts', 'finca-sur'] },
    ]);
  });

  it('no toca a quien no se eligió', () => {
    expect(farmAssignments(USERS, [], 'finca-norte')).toEqual([]);
  });
});
