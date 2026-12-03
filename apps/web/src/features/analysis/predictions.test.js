import { describe, expect, it } from 'vitest';

import { countRecommended, filterRuns, pageOf } from './predictions';

const runs = [
  { id: 1, irrigation_recommended: true },
  { id: 2, irrigation_recommended: false },
  { id: 3, irrigation_recommended: true },
];

describe('filterRuns', () => {
  it('separa las que recomendaron regar de las que no', () => {
    expect(filterRuns(runs, 'all')).toHaveLength(3);
    expect(filterRuns(runs, 'irrigate').map((run) => run.id)).toEqual([1, 3]);
    expect(filterRuns(runs, 'skip').map((run) => run.id)).toEqual([2]);
  });
});

describe('pageOf', () => {
  const items = Array.from({ length: 23 }, (_, index) => index);

  it('corta la página pedida y cuenta las páginas', () => {
    expect(pageOf(items, 3)).toEqual({ items: [20, 21, 22], page: 3, pages: 3 });
  });

  it('corrige una página fuera de rango y una lista vacía tiene una página', () => {
    expect(pageOf(items, 9).page).toBe(3);
    expect(pageOf([], 2)).toEqual({ items: [], page: 1, pages: 1 });
  });
});

describe('countRecommended', () => {
  it('cuenta el total y cuántas recomendaron regar', () => {
    expect(countRecommended(runs)).toEqual({ total: 3, irrigate: 2, skip: 1 });
    expect(countRecommended()).toEqual({ total: 0, irrigate: 0, skip: 0 });
  });
});
