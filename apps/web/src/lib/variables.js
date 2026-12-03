import { formatNumber } from './format';

/**
 * Variables que la web puede mostrar. Es la lista cerrada de docs/diseno/README.md: si una
 * variable no está aquí, el sistema no la mide y no debe aparecer en pantalla. Las claves
 * son las de `readings` en contracts/schemas/telemetry.v2.json.
 *
 * `range` es el rango válido del contrato (mínimo y máximo de cada campo); se usa solo para
 * dibujar barras y medidores, no para decir si un valor es bueno o malo. `tone` elige el
 * color de la variable en tokens.css (--var-<tone>).
 *
 * `states` marca una variable de sí/no (la luz del módulo LDR, ADR 0007): la lectura en vivo
 * es un booleano y se muestra con esos nombres; los agregados de la API (histórico, reportes,
 * entradas del modelo) son la fracción 0–1 de lecturas con luz y se muestran en % (`unit`).
 */
export const SENSOR_VARIABLES = [
  {
    key: 'soil_moisture_pct',
    label: 'Humedad del suelo',
    shortLabel: 'Suelo',
    unit: '%',
    decimals: 1,
    icon: 'sprout',
    range: [0, 100],
    tone: 'soil',
  },
  {
    key: 'air_temperature_c',
    label: 'Temperatura del aire',
    shortLabel: 'Temperatura',
    unit: '°C',
    decimals: 1,
    icon: 'thermometer',
    range: [-20, 60],
    tone: 'temp',
  },
  {
    key: 'air_humidity_pct',
    label: 'Humedad ambiental',
    shortLabel: 'Hum. aire',
    unit: '% HR',
    decimals: 0,
    icon: 'humidity',
    range: [0, 100],
    tone: 'humidity',
  },
  {
    key: 'light_detected',
    label: 'Luz',
    shortLabel: 'Luz',
    unit: '% con luz',
    // En celdas angostas (tabla del reporte en el celular) va solo «%» y la unidad completa
    // en el nombre de la fila.
    shortUnit: '%',
    decimals: 0,
    icon: 'sun',
    range: [0, 100],
    tone: 'light',
    states: { on: 'Iluminado', off: 'Oscuro' },
  },
];

/** pH del suelo: no lo mide el nodo, lo registra el agricultor a mano. */
export const SOIL_PH = {
  key: 'soil_ph',
  label: 'pH del suelo',
  shortLabel: 'pH',
  unit: 'pH',
  decimals: 1,
  icon: 'flask',
  range: [0, 14],
  tone: 'ph',
  manual: true,
};

/** Variables que se pueden consultar en el histórico. */
export const HISTORY_VARIABLES = [...SENSOR_VARIABLES, SOIL_PH];

/**
 * Busca la definición de una variable por su clave.
 *
 * @param {string} key Clave de la variable, p. ej. `soil_moisture_pct`.
 * @returns {typeof SOIL_PH | undefined}
 */
export function getVariable(key) {
  return HISTORY_VARIABLES.find((variable) => variable.key === key);
}

/**
 * Valor de una variable como número para cifras, gráficas y barras. En las variables de sí/no
 * una lectura en vivo vale 100 (sí) o 0 (no) y un agregado 0–1 se pasa a % del tiempo.
 *
 * @param {{ states?: object }} variable Entrada de este archivo.
 * @param {number | boolean | null | undefined} value Valor crudo de la API.
 * @returns {number | null} `null` si no hay valor.
 */
export function toDisplayNumber(variable, value) {
  if (typeof value === 'boolean') return value ? 100 : 0;
  if (typeof value !== 'number' || Number.isNaN(value)) return null;
  return variable.states ? value * 100 : value;
}

/**
 * Nombre del estado de una lectura en vivo de sí/no ("Iluminado" u "Oscuro").
 *
 * @param {{ states?: { on: string, off: string } }} variable
 * @param {unknown} value
 * @returns {string | null} `null` si la variable no es de sí/no o el valor no es booleano.
 */
export function formatState(variable, value) {
  if (!variable.states || typeof value !== 'boolean') return null;
  return value ? variable.states.on : variable.states.off;
}

/**
 * Valor de una variable listo para leer, con su unidad: "38,5 %", "Iluminado" o, para un
 * agregado de luz, "62 % con luz".
 *
 * @param {{ unit: string, shortUnit?: string, decimals: number, states?: { on: string, off: string } }} variable
 * @param {number | boolean | null | undefined} value Valor crudo de la API.
 * @param {{ short?: boolean }} [options] `short` usa `shortUnit` si la variable la tiene ("62 %").
 * @returns {string | null} `null` si no hay valor, para que la vista diga "Sin dato" o "—".
 */
export function formatVariableValue(variable, value, { short = false } = {}) {
  const state = formatState(variable, value);
  if (state) return state;
  const number = formatNumber(toDisplayNumber(variable, value), variable.decimals);
  const unit = short && variable.shortUnit ? variable.shortUnit : variable.unit;
  return number === null ? null : `${number} ${unit}`;
}
