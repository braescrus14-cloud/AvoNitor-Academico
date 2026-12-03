/**
 * Modo claro u oscuro de la web. El modo vive en `<html data-theme>`: los tokens de
 * `styles/tokens.css` cambian con él. Lo pone primero el guion en línea de `index.html`
 * (antes de pintar, para que no parpadee) con la misma regla de `resolveTheme`; después,
 * este módulo lo cambia cuando la persona lo elige o cuando cambia el modo del sistema y
 * ella no ha elegido ninguno.
 */

/** Clave en `localStorage`; también la lee el guion de `index.html`. */
export const THEME_STORAGE_KEY = 'avonitor-theme';
export const THEMES = ['light', 'dark'];

const DARK_QUERY = '(prefers-color-scheme: dark)';
const REDUCED_MOTION_QUERY = '(prefers-reduced-motion: reduce)';
/** Lo que tarda el círculo de la nueva paleta en cubrir la pantalla. */
const REVEAL_MS = 750;
/** Sin View Transitions, los colores se funden durante este tiempo (`.theme-fading`). */
const FADE_MS = 450;
const EASE_OUT = 'cubic-bezier(0.22, 1, 0.36, 1)';

const matches = (query) => window.matchMedia?.(query).matches ?? false;

/**
 * Modo que se ve: el que eligió la persona o, si no eligió, el del sistema.
 *
 * @param {string | null} stored Lo guardado en `localStorage`.
 * @param {boolean} systemDark Si el sistema pide modo oscuro.
 * @returns {'light' | 'dark'}
 */
export function resolveTheme(stored, systemDark) {
  if (THEMES.includes(stored)) return stored;
  return systemDark ? 'dark' : 'light';
}

/**
 * Modo que la persona eligió. En una ventana privada o con el almacenamiento bloqueado
 * `localStorage` lanza un error: entonces se sigue el sistema.
 *
 * @returns {'light' | 'dark' | null}
 */
export function readStoredTheme() {
  try {
    const stored = window.localStorage.getItem(THEME_STORAGE_KEY);
    return THEMES.includes(stored) ? stored : null;
  } catch (error) {
    console.warn('No se pudo leer el modo guardado; se sigue el del sistema.', error);
    return null;
  }
}

function storeTheme(theme) {
  try {
    window.localStorage.setItem(THEME_STORAGE_KEY, theme);
  } catch (error) {
    console.warn(`No se pudo guardar el modo «${theme}»; vale solo para esta visita.`, error);
  }
}

/** @returns {'light' | 'dark'} El modo que se ve ahora. */
export function currentTheme() {
  return document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light';
}

/**
 * Avisa cada vez que cambia el modo, venga de donde venga.
 *
 * @param {() => void} listener
 * @returns {() => void} Cancela la suscripción.
 */
export function subscribeTheme(listener) {
  const observer = new MutationObserver(listener);
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  return () => observer.disconnect();
}

/**
 * Pinta la paleta nueva. Con View Transitions, la paleta nueva crece en un círculo desde
 * `origin` (el botón que se tocó) sobre una foto de la anterior; sin ellas, los colores se
 * funden. Con `prefers-reduced-motion` cambia de golpe.
 *
 * @param {'light' | 'dark'} theme
 * @param {{ x: number, y: number }} [origin] Centro del círculo, en px de la ventana.
 */
function paintTheme(theme, origin) {
  const root = document.documentElement;
  if (root.dataset.theme === theme) return;
  const swap = () => {
    root.dataset.theme = theme;
  };

  if (matches(REDUCED_MOTION_QUERY)) {
    swap();
    return;
  }

  if (!document.startViewTransition) {
    root.classList.add('theme-fading');
    swap();
    window.setTimeout(() => root.classList.remove('theme-fading'), FADE_MS);
    return;
  }

  const { x, y } = origin ?? { x: window.innerWidth / 2, y: 0 };
  const radius = Math.hypot(
    Math.max(x, window.innerWidth - x),
    Math.max(y, window.innerHeight - y),
  );
  const transition = document.startViewTransition(swap);
  transition.ready
    .then(() => {
      root.animate(
        {
          clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${radius}px at ${x}px ${y}px)`],
        },
        { duration: REVEAL_MS, easing: EASE_OUT, pseudoElement: '::view-transition-new(root)' },
      );
    })
    .catch((error) => {
      // Si el navegador salta la transición (pestaña oculta, otra en curso), el modo ya
      // cambió: solo se pierde la animación.
      console.warn(`Se cambió al modo «${theme}» sin animación.`, error);
    });
}

/**
 * Cambia el modo por elección de la persona y lo recuerda en este navegador.
 *
 * @param {'light' | 'dark'} theme
 * @param {{ x: number, y: number }} [origin] Desde dónde crece la paleta nueva.
 */
export function setTheme(theme, origin) {
  storeTheme(theme);
  paintTheme(theme, origin);
}

/**
 * Asegura el modo al arrancar (por si el guion de `index.html` no corrió) y sigue al
 * sistema mientras la persona no haya elegido uno.
 */
export function initTheme() {
  const media = window.matchMedia?.(DARK_QUERY);
  document.documentElement.dataset.theme = resolveTheme(readStoredTheme(), media?.matches);
  media?.addEventListener('change', (event) => {
    if (!readStoredTheme()) paintTheme(resolveTheme(null, event.matches));
  });
}
