/**
 * Piezas del kit que se pueden tocar en la ficha del nodo, en el orden de la lista. `key` es
 * el `data-hotspot` que el generador de la figura pone en sus piezas.
 */
export const NODE_PARTS = [
  { key: 'node', label: 'Nodo', icon: 'chip' },
  { key: 'soil', label: 'Suelo', icon: 'sprout' },
  { key: 'air', label: 'Aire', icon: 'thermometer' },
  { key: 'light', label: 'Luz', icon: 'sun' },
  { key: 'valve', label: 'Válvula', icon: 'valve' },
];

/** Pieza con la que abre la ficha. */
export const DEFAULT_PART = 'node';
