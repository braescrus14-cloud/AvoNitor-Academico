import { useQueryClient } from '@tanstack/react-query';
import { Suspense, lazy, useCallback, useState } from 'react';
import { Outlet, useLocation, useNavigate } from 'react-router';

import { FirstUseGuide } from '@/features/guide/FirstUseGuide';
import { hasSeenGuide, markGuideSeen } from '@/features/guide/seen';
import { useAlerts } from '@/hooks/useAlerts';
import { useDevices } from '@/hooks/useDevices';
import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { useNewAlertToasts } from '@/hooks/useNewAlertToasts';
import { useReportDisplayedAlerts } from '@/hooks/useReportDisplayedAlerts';
import { clearSession, getSession } from '@/lib/auth/session';
import { ROLE_DISPLAY, isSystemAdmin } from '@/lib/roles';

import { ConsoleProvider } from './ConsoleProvider';
import { ConsoleTopBar } from './ConsoleTopBar';
import { MainNav } from './MainNav';
import { MenuSheet } from './MenuSheet';
import { CONSOLE_PATH, systemItemsFor } from './navigation';
import { ScreenErrorBoundary } from './ScreenErrorBoundary';
import './console.css';
import './layout.css';
import './sheet.css';

const NEW_ALERTS = ['new'];

/** El mapa 3D (three.js) se descarga aparte, para que la app arranque rápido. */
const FarmStage = lazy(() =>
  import('@/features/devices/scene/FarmStage').then((module) => ({ default: module.FarmStage })),
);

const PanelFallback = () => (
  <div className="console__loading" role="status">
    <span className="visually-hidden">Cargando…</span>
  </div>
);

/**
 * Marco de las pantallas con sesión: barra superior con pestañas y, en celular, navegación
 * abajo. En «Finca» arma la consola (mapa 3D al centro, panel lateral y línea de tiempo con
 * gráficas); el resto de pantallas son páginas completas con espacio para trabajar.
 *
 * El marco mantiene la conexión en vivo: consulta los nodos y las alertas nuevas al ritmo
 * de lib/live.js (toda pantalla recibe los datos frescos por la caché compartida), avisa
 * cada alerta que llega y le dice a la API cuándo la mostró (V5, P-10).
 *
 * La primera vez que una persona entra en este navegador ve la guía de primer uso
 * (`features/guide`); después la abre desde el menú de la cuenta con «Ver la guía».
 */
export function AppLayout() {
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();
  const [menuOpen, setMenuOpen] = useState(false);
  const user = getSession()?.user;
  const isAdmin = isSystemAdmin(user);
  const showSystem = systemItemsFor(user).length > 0;
  const role = ROLE_DISPLAY[user?.role] ?? ROLE_DISPLAY.farmer;
  const { farm, farms } = useCurrentFarm();
  const devices = useDevices();
  const newAlertsQuery = useAlerts(NEW_ALERTS);
  // El contador es de la finca que se ve; los avisos, de todas: una alerta crítica en otra
  // finca también avisa, y cambiar de finca no repite como nuevas las que ya tenía.
  const noticesQuery = useAlerts(NEW_ALERTS, { allFarms: farms.length > 1 });
  const closeMenu = useCallback(() => setMenuOpen(false), []);
  const [guideOpen, setGuideOpen] = useState(() => !hasSeenGuide(user?.id));
  const closeGuide = useCallback(() => {
    markGuideSeen(user?.id);
    setGuideOpen(false);
  }, [user?.id]);
  function showGuide() {
    setMenuOpen(false);
    setGuideOpen(true);
  }
  useNewAlertToasts(noticesQuery.data);
  useReportDisplayedAlerts(noticesQuery.data);

  const nodes = devices.data ?? [];
  const counts = {
    online: nodes.length ? `${nodes.filter((node) => node.online).length}/${nodes.length}` : '',
    valves: nodes.filter((node) => node.valve_open).length,
    alerts: newAlertsQuery.data?.length ?? 0,
  };
  const consoleView = location.pathname === CONSOLE_PATH;

  function logout() {
    setMenuOpen(false);
    clearSession();
    // Se borran los datos en caché para que otra persona en el mismo equipo no los vea.
    queryClient.clear();
    navigate('/login', { replace: true });
  }

  return (
    // Al cambiar de finca se suelta el nodo elegido y lo escrito en la pantalla: una orden o
    // una medición no puede quedar apuntando a un nodo de la finca anterior.
    <ConsoleProvider key={farm?.id}>
      <div className={consoleView ? 'shell shell--console' : 'shell'}>
        <ConsoleTopBar
          counts={counts}
          live={{ updatedAt: devices.dataUpdatedAt, isError: devices.isError }}
          user={user}
          role={role}
          isAdmin={isAdmin}
          showSystem={showSystem}
          showRange={consoleView}
          onLogout={logout}
          onShowGuide={showGuide}
          onOpenMenu={() => setMenuOpen(true)}
        />
        {consoleView && (
          <div className="console__stage">
            <ScreenErrorBoundary>
              <Suspense fallback={<div className="stage stage--loading" aria-busy="true" />}>
                <FarmStage />
              </Suspense>
            </ScreenErrorBoundary>
          </div>
        )}
        <Suspense fallback={<PanelFallback />}>
          {consoleView ? (
            <ScreenErrorBoundary resetKey={location.pathname}>
              <Outlet />
            </ScreenErrorBoundary>
          ) : (
            <main className="console__page" key={location.pathname}>
              <ScreenErrorBoundary resetKey={location.pathname}>
                <Outlet />
              </ScreenErrorBoundary>
            </main>
          )}
        </Suspense>
        <MainNav alertCount={counts.alerts} />
        <MenuSheet
          open={menuOpen}
          onClose={closeMenu}
          user={user}
          onLogout={logout}
          onShowGuide={showGuide}
        />
        {guideOpen && <FirstUseGuide role={user?.role} onClose={closeGuide} />}
      </div>
    </ConsoleProvider>
  );
}
