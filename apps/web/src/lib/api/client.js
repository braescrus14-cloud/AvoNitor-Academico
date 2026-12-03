import { clearSession, getSession } from '@/lib/auth/session';

const HTTP_UNAUTHORIZED = 401;

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

/**
 * Con `VITE_USE_MOCKS=true` las llamadas las responde `mockServer.js` en el navegador, para
 * revisar las pantallas sin backend. Vite reemplaza la variable al compilar, así que en
 * producción el simulador no entra en el paquete.
 */
export const USE_MOCKS = import.meta.env.VITE_USE_MOCKS === 'true';

/**
 * Error de la API con el código HTTP, para que la vista distinga 401, 409, 422… `message` lleva
 * el código delante («API 409: …») para los registros; `detail` es solo el motivo, para
 * mostrárselo a la persona.
 */
export class ApiError extends Error {
  /**
   * @param {number} status
   * @param {string} detail Mensaje de `{"detail": "..."}` o el cuerpo de la respuesta.
   */
  constructor(status, detail) {
    super(`API ${status}: ${detail}`);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

/**
 * El motivo como texto. FastAPI responde los 422 de validación con `detail` como lista de
 * `{loc, msg}`; sin esto la persona vería «[object Object]».
 */
function detailText(detail) {
  if (Array.isArray(detail)) return detail.map((item) => item?.msg ?? String(item)).join('. ');
  return typeof detail === 'string' ? detail : JSON.stringify(detail);
}

async function readDetail(response) {
  const text = await response.text();
  try {
    return detailText(JSON.parse(text).detail ?? text);
  } catch {
    // La respuesta no es JSON (p. ej. un error del proxy): se usa el texto tal cual.
    return text;
  }
}

/** El navegador ya empezó la descarga al volver de `click()`; la URL del archivo se suelta después. */
const REVOKE_DELAY_MS = 10_000;

/** Lo que dice `attachment; filename="..."`, o `null` si no viene o no se puede leer. */
const FILENAME_PATTERN = /filename="?([^";]+)"?/;

/**
 * Envía la petición con el token de la sesión y devuelve la respuesta si salió bien. Si la
 * API rechaza el token (401), cierra la sesión.
 *
 * @param {string} path
 * @param {RequestInit} options
 * @returns {Promise<Response>}
 * @throws {ApiError}
 */
async function send(path, options) {
  const token = getSession()?.access_token;
  const response = await fetch(`${BASE_URL}/api/v1${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token && { Authorization: `Bearer ${token}` }),
      ...options.headers,
    },
  });
  if (!response.ok) {
    // Con token, un 401 significa que venció o lo revocaron: se borra la sesión y
    // RequireSession lleva al inicio de sesión. Sin token es un login fallido y la sesión no
    // se toca.
    if (response.status === HTTP_UNAUTHORIZED && token) clearSession();
    throw new ApiError(response.status, await readDetail(response));
  }
  return response;
}

/**
 * Llama a la API de AvoNitor (`/api/v1/...`) con el token de la sesión y devuelve el JSON.
 * Si la API rechaza el token (401), cierra la sesión.
 *
 * @param {string} path Ruta relativa a `/api/v1`, con su query string si la tiene.
 * @param {RequestInit} [options]
 * @returns {Promise<any>} El JSON de la respuesta o `null` si es 204.
 * @throws {ApiError} Si la API responde con un código de error.
 */
export async function apiFetch(path, options = {}) {
  if (USE_MOCKS) {
    const { mockFetch } = await import('./mockServer');
    return mockFetch(path, options);
  }
  const response = await send(path, options);
  return response.status === 204 ? null : response.json();
}

/**
 * Descarga un archivo de la API (un CSV) y lo guarda en el equipo. Un enlace directo no
 * serviría: la API pide el token en `Authorization`, y un enlace no lo envía.
 *
 * @param {string} path Ruta relativa a `/api/v1`, con su query string.
 * @param {string} fallbackName Nombre del archivo si la respuesta no deja leer el suyo (en
 *   desarrollo la API está en otro origen y el navegador oculta `Content-Disposition`).
 * @returns {Promise<string>} El nombre con el que se guardó.
 * @throws {ApiError} Si la API responde con un código de error.
 */
export async function apiDownload(path, fallbackName) {
  if (USE_MOCKS) {
    throw new ApiError(
      501,
      'Las descargas necesitan la API: el modo de demostración no las genera.',
    );
  }
  const response = await send(path, {});
  const name =
    response.headers.get('Content-Disposition')?.match(FILENAME_PATTERN)?.[1] ?? fallbackName;
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), REVOKE_DELAY_MS);
  return name;
}

/** Lo que se muestra cuando `fetch` ni siquiera llegó a la API (sin internet, API caída). */
export const NO_CONNECTION_REASON =
  'No hay conexión con el servidor. Revise el internet e intente de nuevo.';

/**
 * El motivo de un error para mostrárselo a la persona: el `detail` de la API sin «API 409:»
 * delante, o un aviso de conexión si la llamada no llegó (el `TypeError` de `fetch` dice
 * «Failed to fetch» en inglés y cambia según el navegador).
 *
 * @param {unknown} error El error de una consulta o mutación de TanStack Query.
 * @returns {string}
 */
export function errorReason(error) {
  if (error instanceof ApiError) return error.detail || `La API respondió ${error.status}.`;
  if (error instanceof TypeError) return NO_CONNECTION_REASON;
  return error instanceof Error ? error.message : String(error);
}
