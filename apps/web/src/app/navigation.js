import { canMaintainNodes, isSystemAdmin } from '@/lib/roles';

import { NODES_PATH, PH_PATH, WEATHER_SERVICE_PATH } from './routes';

/**
 * Destinos de la navegación, agrupados según lo que hace cada tipo de usuario
 * (docs/diseno/README.md, "Navegación"). La sección con `system` es Sistema: el administrador
 * ve todo y el técnico de mantenimiento solo los destinos con `maintainer` [PROVISIONAL].
 */
export const NAV_SECTIONS = [
  {
    title: 'Supervisión',
    items: [
      { to: '/', label: 'Finca', icon: 'mountain', end: true },
      { to: '/historico', label: 'Histórico', icon: 'chart' },
      { to: '/analisis', label: 'Análisis', icon: 'brain' },
      { to: '/reportes', label: 'Reportes', icon: 'report' },
    ],
  },
  {
    title: 'Operación',
    items: [
      { to: '/riego', label: 'Riego', icon: 'drop' },
      { to: '/alertas', label: 'Alertas', icon: 'bell' },
    ],
  },
  {
    title: 'Finca',
    items: [
      { to: NODES_PATH, label: 'Nodos', icon: 'chip', end: true },
      { to: PH_PATH, label: 'pH del suelo', shortLabel: 'pH', icon: 'flask' },
    ],
  },
  {
    title: 'Sistema',
    system: true,
    items: [
      { to: '/sistema/usuarios', label: 'Usuarios', icon: 'users' },
      // El técnico registra y edita nodos aquí; las fincas y los lotes no los toca.
      {
        to: '/sistema/fincas',
        label: 'Fincas y nodos',
        shortLabel: 'Fincas',
        icon: 'trees',
        maintainer: true,
      },
      {
        to: '/sistema/conectar-nodo',
        label: 'Conectar nodo',
        shortLabel: 'Conectar',
        icon: 'wifi',
        maintainer: true,
      },
      { to: '/sistema/levantamiento', label: 'Levantamiento', icon: 'compass', maintainer: true },
      { to: '/sistema/sensores', label: 'Sensores', icon: 'activity', maintainer: true },
      {
        to: WEATHER_SERVICE_PATH,
        label: 'Servicio climático',
        shortLabel: 'Clima',
        icon: 'cloud',
        maintainer: true,
      },
    ],
  },
];

/**
 * Pestañas de la barra superior en tableta y escritorio; `count` dice qué contador lleva.
 * Solo «Finca» es la consola con el mapa 3D y la línea de tiempo: el resto son páginas
 * completas, con espacio para trabajar (ADR 0006). No hay menú «Más»: el pH se registra
 * desde Nodos y el administrador tiene la pestaña Sistema (`SYSTEM_TAB`).
 */
export const MAIN_TABS = [
  { to: '/', label: 'Finca', icon: 'mountain', end: true },
  { to: NODES_PATH, label: 'Nodos', icon: 'chip', end: true, count: 'online' },
  { to: '/riego', label: 'Riego', icon: 'drop', count: 'valves' },
  { to: '/alertas', label: 'Alertas', icon: 'bell', count: 'alerts' },
  { to: '/analisis', label: 'Análisis', icon: 'brain' },
  { to: '/historico', label: 'Histórico', icon: 'chart' },
  { to: '/reportes', label: 'Reportes', icon: 'report' },
];

/** En celular caben cinco destinos fijos abajo. */
const BOTTOM_NAV_SIZE = 5;

/**
 * Barra inferior del celular: las primeras pestañas de escritorio, en el mismo orden, para
 * que quien cambia de equipo encuentre todo en el mismo lugar. El resto (Histórico,
 * Reportes, pH, Sistema) está en el menú que abre el avatar.
 */
export const BOTTOM_NAV_PATHS = MAIN_TABS.slice(0, BOTTOM_NAV_SIZE).map((tab) => tab.to);

/** Pestaña de Sistema; dentro, las subpestañas de `systemItemsFor`. */
export const SYSTEM_TAB = { to: '/sistema', label: 'Sistema', icon: 'shield' };

/** Secciones de Sistema, en el orden de sus subpestañas. */
export const SYSTEM_ITEMS = NAV_SECTIONS.find((section) => section.system).items;

/**
 * Secciones de Sistema que el usuario puede usar: todas el administrador, las de
 * mantenimiento el técnico y ninguna el agricultor.
 *
 * @param {{ role?: string } | undefined} user
 * @returns {typeof SYSTEM_ITEMS}
 */
export function systemItemsFor(user) {
  if (isSystemAdmin(user)) return SYSTEM_ITEMS;
  if (canMaintainNodes(user)) return SYSTEM_ITEMS.filter((item) => item.maintainer);
  return [];
}

/**
 * Si el usuario puede abrir una ruta de Sistema. Al técnico se le cierran solo las secciones
 * del administrador, así siguen sirviendo `/sistema` y las direcciones viejas que redirigen.
 *
 * @param {{ role?: string } | undefined} user
 * @param {string} pathname
 * @returns {boolean}
 */
export function canOpenSystemPath(user, pathname) {
  if (isSystemAdmin(user)) return true;
  if (!canMaintainNodes(user)) return false;
  const adminOnly = SYSTEM_ITEMS.filter((item) => !item.maintainer);
  return !adminOnly.some((item) => pathname === item.to || pathname.startsWith(`${item.to}/`));
}

/** Ruta de la consola: vista general con el mapa 3D, la línea de tiempo y las gráficas. */
export const CONSOLE_PATH = '/';

/** Página de presentación pública: lo primero que ve quien abre el sitio sin sesión. */
export const LANDING_PATH = '/inicio';

/**
 * A dónde mandar a quien entra a una ruta interna sin sesión. La raíz del sitio lleva a la
 * presentación; cualquier otra ruta (un enlace a Riego o a una alerta) va al inicio de
 * sesión y recuerda la ruta para volver a ella después de entrar.
 *
 * @param {string} pathname Ruta que se intentó abrir.
 * @returns {{ to: string, state?: { from: string } }}
 */
export function signedOutRedirect(pathname) {
  if (pathname === CONSOLE_PATH) return { to: LANDING_PATH };
  return { to: '/login', state: { from: pathname } };
}

/** Pantalla para cambiar la contraseña temporal (P-27). */
export const CHANGE_PASSWORD_PATH = '/cambiar-contrasena';

/**
 * A dónde mandar a quien tiene sesión pero entró con la contraseña temporal: solo puede ir
 * a cambiarla (la API responde 403 en lo demás) y después vuelve a la ruta que pidió.
 *
 * @param {string} pathname Ruta que se intentó abrir.
 * @param {boolean} mustChange Si la sesión pide cambiar la contraseña.
 * @returns {{ to: string, state: { from: string } } | null} `null` si puede seguir.
 */
export function passwordChangeRedirect(pathname, mustChange) {
  if (!mustChange || pathname === CHANGE_PASSWORD_PATH) return null;
  return { to: CHANGE_PASSWORD_PATH, state: { from: pathname } };
}

/**
 * Secciones visibles para un usuario; la de Sistema, solo con lo que puede usar.
 *
 * @param {{ role?: string } | undefined} user
 */
export function sectionsFor(user) {
  return NAV_SECTIONS.flatMap((section) => {
    if (!section.system) return [section];
    const items = systemItemsFor(user);
    return items.length > 0 ? [{ ...section, items }] : [];
  });
}
