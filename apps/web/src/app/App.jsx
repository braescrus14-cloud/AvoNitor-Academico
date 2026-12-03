import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MotionConfig } from 'motion/react';
import { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router';
import { Toaster } from 'sonner';

import { ChangePasswordPage } from '@/features/auth/ChangePasswordPage';
import { LoginPage } from '@/features/auth/LoginPage';
import { DashboardPage } from '@/features/dashboard/DashboardPage';
import { PRIVACY_PATH, TERMS_PATH } from '@/lib/legal';

import { AppLayout } from './AppLayout';
import { ConsoleProvider } from './ConsoleProvider';
import { LegacyDetailRedirect } from './LegacyDetailRedirect';
import { CHANGE_PASSWORD_PATH, LANDING_PATH } from './navigation';
import { NotFoundPage } from './NotFoundPage';
import { RequireSession } from './RequireSession';
import { RequireSystemAccess } from './RequireSystemAccess';
import {
  CONNECT_NODE_PATH,
  NODES_PATH,
  NODE_DETAIL_PATH,
  PH_PATH,
  REPORTS_PATH,
  REPORT_DETAIL_PATH,
  WEATHER_SERVICE_PATH,
} from './routes';
import { ScreenErrorBoundary } from './ScreenErrorBoundary';
import { SystemHome } from './SystemHome';
import { SystemSection } from './SystemSection';

/** Un reintento basta: en campo la señal va y viene, pero no se quiere esperar demasiado. */
const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1 } } });

/**
 * Carga una pantalla solo cuando se visita. El panel y el inicio de sesión van en el paquete
 * inicial; el resto (la presentación, que no necesita quien ya tiene sesión, y sobre todo el
 * histórico, por Recharts) se descarga al abrirlo, para que la app arranque rápido con
 * datos móviles.
 */
const lazyPage = (importPage, exportName) =>
  lazy(() => importPage().then((module) => ({ default: module[exportName] })));

const LandingPage = lazyPage(() => import('@/features/landing/LandingPage'), 'LandingPage');
const LegalPage = lazyPage(() => import('@/features/legal/LegalPage'), 'LegalPage');
const HistoryPage = lazyPage(() => import('@/features/telemetry/HistoryPage'), 'HistoryPage');
const PhRecordPage = lazyPage(() => import('@/features/telemetry/PhRecordPage'), 'PhRecordPage');
const IrrigationPage = lazyPage(
  () => import('@/features/irrigation/IrrigationPage'),
  'IrrigationPage',
);
const AlertsPage = lazyPage(() => import('@/features/alerts/AlertsPage'), 'AlertsPage');
const FarmPage = lazyPage(() => import('@/features/devices/FarmPage'), 'FarmPage');
const NodeDetailPage = lazyPage(
  () => import('@/features/devices/NodeDetailPage'),
  'NodeDetailPage',
);
const AnalysisPage = lazyPage(() => import('@/features/analysis/AnalysisPage'), 'AnalysisPage');
const ReportsPage = lazyPage(() => import('@/features/reports/ReportsPage'), 'ReportsPage');
const ReportDetailPage = lazyPage(
  () => import('@/features/reports/ReportDetailPage'),
  'ReportDetailPage',
);
const UsersPage = lazyPage(() => import('@/features/system/UsersPage'), 'UsersPage');
const FarmsPage = lazyPage(() => import('@/features/system/FarmsPage'), 'FarmsPage');
const ConnectNodePage = lazyPage(
  () => import('@/features/system/ConnectNodePage'),
  'ConnectNodePage',
);
const SensorsPage = lazyPage(() => import('@/features/system/SensorsPage'), 'SensorsPage');
const SurveyPage = lazyPage(() => import('@/features/survey/SurveyPage'), 'SurveyPage');
const WeatherServicePage = lazyPage(
  () => import('@/features/system/WeatherServicePage'),
  'WeatherServicePage',
);

/** Raíz de la web: datos del servidor, rutas y avisos. */
export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      {/* Las animaciones de motion respetan «reducir movimiento» del sistema, como el CSS. */}
      <MotionConfig reducedMotion="user">
        <BrowserRouter>
          {/* Último recurso: un error fuera de las pantallas (inicio de sesión, presentación o la
              barra superior) muestra un aviso en vez de dejar la página en blanco. */}
          <ScreenErrorBoundary fullPage>
            <Suspense fallback={null}>
              <Routes>
                {/* La presentación lleva una consola de demostración con su propia línea de tiempo. */}
                <Route
                  path={LANDING_PATH}
                  element={
                    <ConsoleProvider>
                      <LandingPage />
                    </ConsoleProvider>
                  }
                />
                <Route path="/login" element={<LoginPage />} />
                <Route path={PRIVACY_PATH} element={<LegalPage kind="privacy" />} />
                <Route path={TERMS_PATH} element={<LegalPage kind="terms" />} />
                <Route element={<RequireSession />}>
                  <Route path={CHANGE_PASSWORD_PATH} element={<ChangePasswordPage />} />
                  <Route element={<AppLayout />}>
                    <Route path="/" element={<DashboardPage />} />
                    <Route path="/historico" element={<HistoryPage />} />
                    <Route path="/riego" element={<IrrigationPage />} />
                    <Route path="/alertas" element={<AlertsPage />} />
                    <Route path={NODES_PATH} element={<FarmPage />} />
                    <Route path={PH_PATH} element={<PhRecordPage />} />
                    <Route path={NODE_DETAIL_PATH} element={<NodeDetailPage />} />
                    <Route path="/analisis" element={<AnalysisPage />} />
                    <Route path={REPORTS_PATH} element={<ReportsPage />} />
                    <Route path={REPORT_DETAIL_PATH} element={<ReportDetailPage />} />
                    {/* Direcciones viejas: llevan a las nuevas, sin el identificador. */}
                    <Route path="/finca" element={<Navigate to={NODES_PATH} replace />} />
                    <Route path="/finca/ph" element={<Navigate to={PH_PATH} replace />} />
                    <Route
                      path="/finca/nodos/:nodeId"
                      element={<LegacyDetailRedirect kind="node" />}
                    />
                    <Route
                      path="/reportes/:reportId"
                      element={<LegacyDetailRedirect kind="report" />}
                    />
                    <Route element={<RequireSystemAccess />}>
                      <Route path="/sistema" element={<SystemHome />} />
                      <Route element={<SystemSection />}>
                        <Route path="/sistema/usuarios" element={<UsersPage />} />
                        <Route path="/sistema/fincas" element={<FarmsPage />} />
                        <Route path={CONNECT_NODE_PATH} element={<ConnectNodePage />} />
                        <Route path="/sistema/levantamiento" element={<SurveyPage />} />
                        <Route path="/sistema/sensores" element={<SensorsPage />} />
                        <Route path={WEATHER_SERVICE_PATH} element={<WeatherServicePage />} />
                        <Route
                          path="/sistema/clima"
                          element={<Navigate to={WEATHER_SERVICE_PATH} replace />}
                        />
                      </Route>
                    </Route>
                    <Route path="*" element={<NotFoundPage />} />
                  </Route>
                </Route>
              </Routes>
            </Suspense>
          </ScreenErrorBoundary>
        </BrowserRouter>
        {/* Avisos breves que confirman cada acción (riego, alertas, pH) sin tapar la pantalla. */}
        <Toaster position="top-center" toastOptions={{ className: 'toast' }} offset={16} />
      </MotionConfig>
    </QueryClientProvider>
  );
}
