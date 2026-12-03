/**
 * Sesión del usuario en el navegador. Se guarda en localStorage para que el agricultor no
 * tenga que volver a entrar cada vez que abre la aplicación en el campo. Si backend
 * decide usar cookies httpOnly, solo cambia este archivo.
 */
const STORAGE_KEY = 'avonitor.session';
/** Aviso interno de que la sesión cambió en esta pestaña (`storage` solo avisa a las otras). */
const SESSION_CHANGED_EVENT = 'avonitor:session-changed';

/**
 * @typedef {{
 *   access_token: string,
 *   user: { id: string, name: string, email: string, role: string },
 *   password_change_required?: true,
 * }} Session
 */

function notifySessionChanged() {
  window.dispatchEvent(new Event(SESSION_CHANGED_EVENT));
}

/** @returns {Session | null} La sesión guardada o `null` si no hay una válida. */
export function getSession() {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (!raw) return null;
  try {
    const session = JSON.parse(raw);
    // Un valor ajeno o a medio escribir («null», «{}») no es una sesión: sin token, la API
    // respondería 401 a todo y la persona quedaría atrapada en pantallas vacías.
    if (typeof session?.access_token === 'string' && session.access_token) return session;
    console.error('Sesión guardada sin token; se descarta.');
  } catch (error) {
    console.error('Sesión guardada ilegible; se descarta.', error);
  }
  localStorage.removeItem(STORAGE_KEY);
  return null;
}

/** @returns {boolean} Si hay una sesión válida; sirve de instantánea estable para React. */
export function hasSession() {
  return getSession() !== null;
}

/**
 * Guarda el token y el usuario. Si la API pide cambiar la contraseña temporal (P-27), lo
 * recuerda: con ese token el resto de rutas responde 403 hasta cambiarla.
 *
 * @param {Session & { password_change_required?: boolean }} session Respuesta de
 *   `POST /auth/login`.
 */
export function saveSession(session) {
  const stored = { access_token: session.access_token, user: session.user };
  if (session.password_change_required) stored.password_change_required = true;
  localStorage.setItem(STORAGE_KEY, JSON.stringify(stored));
  notifySessionChanged();
}

/** @returns {boolean} Si la persona entró con una contraseña temporal y aún no la cambia. */
export function passwordChangeRequired() {
  return getSession()?.password_change_required === true;
}

/**
 * Deja la sesión como activa después de `POST /auth/password`: el token sigue sirviendo y
 * el usuario vuelve actualizado.
 *
 * @param {Session['user']} user Respuesta de `POST /auth/password`.
 */
export function completePasswordChange(user) {
  const session = getSession();
  if (!session) return;
  saveSession({ access_token: session.access_token, user: { ...session.user, ...user } });
}

/** Borra la sesión (al salir o cuando la API dice que el token ya no vale). */
export function clearSession() {
  localStorage.removeItem(STORAGE_KEY);
  notifySessionChanged();
}

/**
 * Avisa cuando la sesión cambia en esta pestaña o en otra del mismo navegador, para que
 * cerrar sesión o un token vencido saquen a la persona de las pantallas internas.
 *
 * @param {() => void} listener
 * @returns {() => void} Función que cancela la suscripción.
 */
export function subscribeSession(listener) {
  const onStorage = (event) => {
    if (event.key === null || event.key === STORAGE_KEY) listener();
  };
  window.addEventListener(SESSION_CHANGED_EVENT, listener);
  window.addEventListener('storage', onStorage);
  return () => {
    window.removeEventListener(SESSION_CHANGED_EVENT, listener);
    window.removeEventListener('storage', onStorage);
  };
}
