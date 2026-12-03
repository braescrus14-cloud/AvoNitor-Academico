import { Color } from 'three';

const SCENE_COLORS = [
  'grass',
  'earth',
  'rock',
  'soil-dry',
  'soil-wet',
  'canopy',
  'canopy-light',
  'forest',
  'trunk',
  'water',
  'pipe',
  'road',
  'structure',
  'sky-day',
  'sky-dusk',
  'sky-night',
  'moonlight',
  'node',
  'node-online',
  'node-offline',
  'alert',
  'select',
  'rain',
  'sky-storm',
  'soil-cracked',
  'canopy-dry',
  'dust',
];

/** Color de respaldo si un token no está definido: gris neutro, se nota que falta. */
const MISSING_COLOR = '#888888';

const camel = (name) => name.replace(/-(\w)/g, (_, letter) => letter.toUpperCase());

/**
 * Lee los colores del croquis 3D de los tokens `--scene-*` (styles/tokens.css), para que el
 * mapa use la misma paleta que el resto de la app y cambie con el modo oscuro.
 *
 * @returns {Record<string, Color>} Claves en camelCase: `soilDry`, `skyDay`…
 */
export function readScenePalette() {
  const style = getComputedStyle(document.documentElement);
  return Object.fromEntries(
    SCENE_COLORS.map((name) => {
      const value = style.getPropertyValue(`--scene-${name}`).trim();
      return [camel(name), new Color(value || MISSING_COLOR)];
    }),
  );
}
