/**
 * WebGL disponible en este navegador. Sin él (equipos viejos, pruebas) las vistas 3D caen a
 * su versión plana.
 *
 * @returns {boolean}
 */
export function supportsWebGL() {
  if (typeof WebGLRenderingContext === 'undefined') return false;
  try {
    const canvas = document.createElement('canvas');
    return Boolean(canvas.getContext('webgl2') ?? canvas.getContext('webgl'));
  } catch (error) {
    console.warn('WebGL no está disponible; se muestra la versión plana.', error);
    return false;
  }
}
