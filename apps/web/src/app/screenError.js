/**
 * Mensajes con los que los navegadores avisan que no pudieron descargar un pedazo de la
 * aplicación (`import()` de una pantalla). Pasa cuando se publica una versión nueva mientras
 * la pestaña sigue abierta: los archivos viejos ya no existen y solo recargar lo arregla.
 */
const CHUNK_LOAD_MESSAGES = [
  'Failed to fetch dynamically imported module', // Chrome y Edge
  'error loading dynamically imported module', // Firefox
  'Importing a module script failed', // Safari
  'Unable to preload CSS', // Vite, cuando falla la hoja de estilos de la pantalla
];

/**
 * ¿El error es de descarga de código (se arregla recargando) y no de la pantalla?
 *
 * @param {unknown} error
 * @returns {boolean}
 */
export function isChunkLoadError(error) {
  const message = error instanceof Error ? error.message : String(error ?? '');
  return CHUNK_LOAD_MESSAGES.some((known) => message.includes(known));
}
