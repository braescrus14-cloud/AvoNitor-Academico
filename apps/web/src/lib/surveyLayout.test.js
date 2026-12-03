import { describe, expect, it } from 'vitest';

import { estimatedNote, pointsAlong, surveyedTrees } from './surveyLayout';

describe('pointsAlong', () => {
  it('reparte los puntos a la misma distancia aunque la línea quiebre', () => {
    const elbow = [
      [0, 0],
      [10, 0],
      [10, 10],
    ];
    expect(pointsAlong(elbow, 5)).toEqual([
      [0, 0],
      [5, 0],
      [10, 0],
      [10, 5],
      [10, 10],
    ]);
  });

  it('con un solo punto devuelve el inicio', () => {
    expect(pointsAlong([[1, 2]], 3)).toEqual([[1, 2]]);
  });
});

describe('surveyedTrees', () => {
  const row = (treeCount, spacing = null) => ({
    kind: 'tree_row',
    treeCount,
    spacing,
    points: [
      [0, 0],
      [21, 0],
    ],
  });

  it('pone en la hilera los árboles que contó la API y suma los sueltos', () => {
    const trees = surveyedTrees([row(4), { kind: 'tree', points: [[5, 5]] }]);
    expect(trees.map(({ x }) => x)).toEqual([0, 7, 14, 21, 5]);
    expect(trees.at(-1).row).toBe(1);
  });

  it('sin el conteo de la API usa la distancia entre árboles de la hilera', () => {
    expect(surveyedTrees([row(null, 3)])).toHaveLength(8);
  });
});

describe('estimatedNote', () => {
  it('dice qué partes son estimadas, o que falta todo el levantamiento', () => {
    const none = { lots: false, trees: false, pipes: false, tank: false };
    expect(estimatedNote(none)).toBeNull();
    expect(estimatedNote({ ...none, trees: true, tank: true })).toBe(
      'Aproximado: árboles y tanque',
    );
    expect(estimatedNote({ lots: true, trees: true, pipes: true, tank: true })).toBe(
      'Croquis aproximado: la finca aún no está levantada',
    );
  });

  it('con algo levantado (lindero, sitios de nodo) no dice que falta todo', () => {
    const all = { lots: true, trees: true, pipes: true, tank: true };
    expect(estimatedNote(all, true)).toBe('Aproximado: lotes, árboles, red de riego y tanque');
  });
});
