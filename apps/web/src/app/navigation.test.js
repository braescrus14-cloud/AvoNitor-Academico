import { describe, expect, it } from 'vitest';

import {
  BOTTOM_NAV_PATHS,
  CHANGE_PASSWORD_PATH,
  CONSOLE_PATH,
  LANDING_PATH,
  MAIN_TABS,
  NAV_SECTIONS,
  SYSTEM_ITEMS,
  canOpenSystemPath,
  passwordChangeRedirect,
  sectionsFor,
  signedOutRedirect,
  systemItemsFor,
} from './navigation';

const ADMIN = { role: 'admin' };
const TECHNICIAN = { role: 'technician' };
const FARMER = { role: 'farmer' };

describe('Sistema según el rol', () => {
  const paths = (items) => items.map((item) => item.to);

  it('el administrador ve todas las secciones; el agricultor, ninguna', () => {
    expect(systemItemsFor(ADMIN)).toEqual(SYSTEM_ITEMS);
    expect(systemItemsFor(FARMER)).toEqual([]);
    expect(sectionsFor(FARMER).map((section) => section.title)).not.toContain('Sistema');
  });

  it('el técnico ve solo lo de mantenimiento, sin Usuarios', () => {
    expect(paths(systemItemsFor(TECHNICIAN))).toEqual([
      '/sistema/fincas',
      '/sistema/conectar-nodo',
      '/sistema/levantamiento',
      '/sistema/sensores',
      '/sistema/servicio-climatico',
    ]);
    const system = sectionsFor(TECHNICIAN).find((section) => section.title === 'Sistema');
    expect(paths(system.items)).toEqual(paths(systemItemsFor(TECHNICIAN)));
  });

  it('una dirección guardada de Usuarios no se le abre al técnico ni al agricultor', () => {
    expect(canOpenSystemPath(ADMIN, '/sistema/usuarios')).toBe(true);
    expect(canOpenSystemPath(TECHNICIAN, '/sistema/usuarios')).toBe(false);
    expect(canOpenSystemPath(TECHNICIAN, '/sistema/sensores')).toBe(true);
    // La entrada de Sistema y las direcciones viejas redirigen a lo que sí puede usar.
    expect(canOpenSystemPath(TECHNICIAN, '/sistema')).toBe(true);
    expect(canOpenSystemPath(TECHNICIAN, '/sistema/clima')).toBe(true);
    expect(canOpenSystemPath(FARMER, '/sistema/sensores')).toBe(false);
    expect(canOpenSystemPath(undefined, '/sistema')).toBe(false);
  });
});

describe('passwordChangeRedirect', () => {
  it('con la contraseña temporal, cualquier ruta lleva a cambiarla y recuerda a dónde iba', () => {
    expect(passwordChangeRedirect('/riego', true)).toEqual({
      to: CHANGE_PASSWORD_PATH,
      state: { from: '/riego' },
    });
  });

  it('no redirige en la propia pantalla del cambio ni a quien ya la cambió', () => {
    expect(passwordChangeRedirect(CHANGE_PASSWORD_PATH, true)).toBeNull();
    expect(passwordChangeRedirect('/riego', false)).toBeNull();
  });
});

describe('signedOutRedirect', () => {
  it('lleva la raíz del sitio a la presentación', () => {
    expect(signedOutRedirect(CONSOLE_PATH)).toEqual({ to: LANDING_PATH });
  });

  it('manda las rutas internas al inicio de sesión y recuerda a dónde iba', () => {
    expect(signedOutRedirect('/riego')).toEqual({ to: '/login', state: { from: '/riego' } });
  });
});

describe('BOTTOM_NAV_PATHS', () => {
  it('la barra del celular sigue el orden de las pestañas de escritorio', () => {
    expect(BOTTOM_NAV_PATHS).toEqual(MAIN_TABS.slice(0, 5).map((tab) => tab.to));
    expect(BOTTOM_NAV_PATHS).toEqual(['/', '/nodos', '/riego', '/alertas', '/analisis']);
  });

  it('cada destino de la barra existe en las secciones de navegación', () => {
    const paths = NAV_SECTIONS.flatMap((section) => section.items.map((item) => item.to));
    expect(BOTTOM_NAV_PATHS.every((path) => paths.includes(path))).toBe(true);
  });
});

describe('direcciones limpias', () => {
  it('ninguna ruta del menú lleva un identificador ni un parámetro', () => {
    const paths = [
      ...NAV_SECTIONS.flatMap((section) => section.items.map((item) => item.to)),
      ...MAIN_TABS.map((tab) => tab.to),
    ];
    expect(paths.filter((path) => /[:?]/.test(path))).toEqual([]);
  });
});

describe('navegación sin «Más»', () => {
  const tabPaths = MAIN_TABS.map((tab) => tab.to);

  it('la barra del celular son las primeras pestañas de escritorio, en el mismo orden', () => {
    expect(BOTTOM_NAV_PATHS).toEqual(tabPaths.slice(0, BOTTOM_NAV_PATHS.length));
  });

  it('todo destino que no es de Sistema es una pestaña o se abre desde Nodos (pH)', () => {
    const destinations = NAV_SECTIONS.filter((section) => !section.system).flatMap((section) =>
      section.items.map((item) => item.to),
    );
    const missing = destinations.filter((to) => !tabPaths.includes(to));
    expect(missing).toEqual(['/nodos/ph']);
  });
});
