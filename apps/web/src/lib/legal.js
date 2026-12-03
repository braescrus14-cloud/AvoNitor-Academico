/**
 * Responsable del tratamiento y versión vigente de los documentos legales. Son los datos
 * institucionales públicos de la UTS y del CIAI, los mismos que usa el CIAI Hub.
 *
 * Al cambiar el texto de la política o de los términos (`features/legal/privacyPolicy.js`,
 * `termsOfUse.js`) se actualiza `LEGAL_VERSION`. Cuando la API registre la aceptación de
 * cada cuenta, una versión nueva obliga a pedirla otra vez si amplía lo que se trata
 * (Ley 1581 de 2012: autorización previa, expresa e informada).
 */
export const LEGAL_ENTITY = Object.freeze({
  responsible: 'Unidades Tecnológicas de Santander (UTS)',
  unit: 'Centro de Innovación e Inteligencia Artificial (CIAI)',
  nit: '890.208.727-1',
  address: 'Calle de los Estudiantes #9-82, Ciudadela Real de Minas, Bucaramanga, Santander',
  phone: '01 8000 940203',
  dataEmail: 'ciai@correo.uts.edu.co',
});

/** Fecha de la versión vigente (AAAA-MM-DD) de la política y de los términos. */
export const LEGAL_VERSION = '2026-11-28';

/** Rutas públicas de los documentos legales. */
export const PRIVACY_PATH = '/privacidad';
export const TERMS_PATH = '/terminos';
