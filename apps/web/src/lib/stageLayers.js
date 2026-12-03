/**
 * Capas del mapa 3D de la finca, en el orden del panel «Capas». `opacity` indica que la
 * capa tiene control de opacidad y con qué valor arranca (0–1).
 */
export const STAGE_LAYERS = [
  { key: 'orchard', label: 'Árboles de aguacate', icon: 'trees', on: true },
  { key: 'moisture', label: 'Humedad del suelo', icon: 'sprout', on: true, opacity: 0.75 },
  { key: 'weather', label: 'Lluvia y suelo seco', icon: 'rain', on: true },
  { key: 'irrigation', label: 'Red de riego', icon: 'waves', on: true, opacity: 1 },
  { key: 'signal', label: 'Señal Wi-Fi de los nodos', icon: 'wifi', on: false, opacity: 0.6 },
  { key: 'lots', label: 'Límites de los lotes', icon: 'grid', on: true },
  { key: 'labels', label: 'Etiquetas', icon: 'tag', on: true },
  { key: 'forest', label: 'Bosque alrededor', icon: 'mountain', on: true },
];

/** Estado inicial de las capas: `{ [key]: { on, opacity } }`. */
export function initialLayers() {
  return Object.fromEntries(
    STAGE_LAYERS.map((layer) => [layer.key, { on: layer.on, opacity: layer.opacity ?? 1 }]),
  );
}
