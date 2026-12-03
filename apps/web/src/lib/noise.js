/**
 * Ruido determinista para dibujar el relieve y la vegetación de la finca en 3D. No viene de
 * un modelo de elevación real: es un croquis estilizado, siempre igual para la misma
 * semilla, para que la finca se vea idéntica en cada visita.
 */

/** Generador pseudoaleatorio con semilla (mulberry32): mismo resultado en cada carga. */
export function seededRandom(seed) {
  let value = seed >>> 0;
  return () => {
    value = (value + 0x6d2b79f5) >>> 0;
    let mixed = value;
    mixed = Math.imul(mixed ^ (mixed >>> 15), mixed | 1);
    mixed ^= mixed + Math.imul(mixed ^ (mixed >>> 7), mixed | 61);
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
}

/** Valor fijo entre 0 y 1 para cada punto entero de la grilla. */
function lattice(x, z) {
  const hash = Math.sin(x * 127.1 + z * 311.7) * 43758.5453;
  return hash - Math.floor(hash);
}

const smooth = (t) => t * t * (3 - 2 * t);

/**
 * Ruido de valor suavizado en 2D.
 *
 * @param {number} x
 * @param {number} z
 * @returns {number} Entre 0 y 1.
 */
export function valueNoise(x, z) {
  const x0 = Math.floor(x);
  const z0 = Math.floor(z);
  const tx = smooth(x - x0);
  const tz = smooth(z - z0);
  const top = lattice(x0, z0) + (lattice(x0 + 1, z0) - lattice(x0, z0)) * tx;
  const bottom = lattice(x0, z0 + 1) + (lattice(x0 + 1, z0 + 1) - lattice(x0, z0 + 1)) * tx;
  return top + (bottom - top) * tz;
}

/**
 * Suma de varias octavas de ruido (fBm): colinas grandes con detalle pequeño encima.
 *
 * @param {number} x
 * @param {number} z
 * @param {number} [octaves=4]
 * @returns {number} Aproximadamente entre 0 y 1.
 */
export function fbm(x, z, octaves = 4) {
  let total = 0;
  let amplitude = 0.5;
  let frequency = 1;
  let norm = 0;
  for (let octave = 0; octave < octaves; octave += 1) {
    total += amplitude * valueNoise(x * frequency, z * frequency);
    norm += amplitude;
    amplitude *= 0.5;
    frequency *= 2;
  }
  return total / norm;
}
