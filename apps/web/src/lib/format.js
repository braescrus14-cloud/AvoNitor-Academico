/**
 * Formatos de presentación en español de Colombia. Solo dan forma a los datos que llegan de
 * la API; no deciden nada sobre ellos.
 */
const LOCALE = 'es-CO';

const dateTimeFormat = new Intl.DateTimeFormat(LOCALE, {
  day: 'numeric',
  month: 'short',
  hour: 'numeric',
  minute: '2-digit',
});
const timeFormat = new Intl.DateTimeFormat(LOCALE, { hour: 'numeric', minute: '2-digit' });
const dayFormat = new Intl.DateTimeFormat(LOCALE, { day: 'numeric', month: 'short' });

/**
 * Número con separadores locales y decimales fijos.
 *
 * @param {number | null | undefined} value
 * @param {number} [decimals=0]
 * @returns {string | null} `null` si no hay valor, para que la vista diga "Sin dato".
 */
export function formatNumber(value, decimals = 0) {
  if (value === null || value === undefined || Number.isNaN(value)) return null;
  const text = value.toLocaleString(LOCALE, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
  // -0,4 con 0 decimales se escribiría «-0»: lo que redondea a cero es cero. Se quita el signo
  // del texto y no se redondea antes con `toFixed`, que convierte 0,15 en 0,1.
  return /^-0(,0+)?$/.test(text) ? text.slice(1) : text;
}

/** Fecha y hora corta ("7 oct, 9:30 a. m.") a partir de un ISO 8601. */
export function formatDateTime(iso) {
  return dateTimeFormat.format(new Date(iso));
}

/** Solo la hora ("9:30 a. m.") a partir de un ISO 8601. */
export function formatTime(iso) {
  return timeFormat.format(new Date(iso));
}

/** Solo el día ("7 oct") a partir de un ISO 8601 o de una marca de tiempo en ms. */
export function formatDay(value) {
  return dayFormat.format(new Date(value));
}

/**
 * Duración legible a partir de segundos: "45 s", "5 min", "1 h 30 min".
 *
 * @param {number} seconds
 * @returns {string}
 */
export function formatDuration(seconds) {
  if (seconds < 60) return `${seconds} s`;
  const totalMinutes = Math.round(seconds / 60);
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  if (hours === 0) return `${minutes} min`;
  return minutes === 0 ? `${hours} h` : `${hours} h ${minutes} min`;
}

/**
 * Valor para un `<input type="datetime-local">` en la hora local del dispositivo.
 *
 * @param {Date} date
 * @returns {string} Formato `AAAA-MM-DDTHH:mm`.
 */
export function toDateTimeLocalValue(date) {
  const offsetMs = date.getTimezoneOffset() * 60_000;
  return new Date(date.getTime() - offsetMs).toISOString().slice(0, 16);
}

/**
 * Cuenta regresiva "m:ss" (o "h:mm:ss" desde una hora) a partir de milisegundos.
 *
 * @param {number} ms Tiempo restante; los negativos se muestran como 0:00.
 * @returns {string}
 */
export function formatCountdown(ms) {
  const totalSeconds = Math.max(0, Math.ceil(ms / 1000));
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = String(totalSeconds % 60).padStart(2, '0');
  if (hours === 0) return `${minutes}:${seconds}`;
  return `${hours}:${String(minutes).padStart(2, '0')}:${seconds}`;
}

/** Por debajo de este tiempo una lectura se muestra como "ahora" en vez de contar segundos. */
const JUST_NOW_S = 5;

/**
 * Tiempo transcurrido desde un instante: "ahora", "hace 12 s", "hace 3 min", "hace 2 h" y,
 * pasado un día, la fecha corta. Sirve para que la hora de cada dato avance sola.
 *
 * @param {string | number | Date} value Instante pasado (ISO 8601 o ms).
 * @param {number} now Hora actual en ms (de `useNow`, para que el render sea puro).
 * @returns {string}
 */
export function formatTimeAgo(value, now) {
  const elapsedS = Math.max(0, Math.round((now - new Date(value).getTime()) / 1000));
  if (elapsedS < JUST_NOW_S) return 'ahora';
  if (elapsedS < 60) return `hace ${elapsedS} s`;
  const minutes = Math.floor(elapsedS / 60);
  if (minutes < 60) return `hace ${minutes} min`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `hace ${hours} h`;
  return formatDateTime(value);
}

/**
 * Número con signo explícito para mostrar cambios ("+0,3", "−1,2", "0,0").
 *
 * @param {number} value
 * @param {number} [decimals=0]
 * @returns {string}
 */
export function formatSignedNumber(value, decimals = 0) {
  const rounded = Number(value.toFixed(decimals));
  const magnitude = formatNumber(Math.abs(rounded), decimals);
  if (rounded > 0) return `+${magnitude}`;
  // Signo menos tipográfico (U+2212): se lee mejor que el guion junto a una cifra.
  if (rounded < 0) return `−${magnitude}`;
  return magnitude;
}

const longDateFormat = new Intl.DateTimeFormat(LOCALE, {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
});

/** Fecha larga para encabezados ("martes, 7 de octubre"). */
export function formatLongDate(date) {
  return longDateFormat.format(date);
}

/**
 * Saludo según la hora local del dispositivo.
 *
 * @param {Date} date
 * @returns {'Buenos días' | 'Buenas tardes' | 'Buenas noches'}
 */
export function greetingFor(date) {
  const hour = date.getHours();
  if (hour >= 5 && hour < 12) return 'Buenos días';
  if (hour >= 12 && hour < 19) return 'Buenas tardes';
  return 'Buenas noches';
}

/**
 * Número escrito por una persona, con coma o punto decimal («7,1193» o «7.1193»).
 *
 * @param {string} text
 * @returns {number | null} `null` si está vacío y `NaN` si no es un número.
 */
export function parseDecimalInput(text) {
  const trimmed = text.trim();
  if (trimmed === '') return null;
  return /^-?\d+([.,]\d+)?$/.test(trimmed) ? Number(trimmed.replace(',', '.')) : Number.NaN;
}
