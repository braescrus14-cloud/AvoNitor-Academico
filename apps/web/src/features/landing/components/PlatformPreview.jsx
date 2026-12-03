import { Icon } from '@/components/ui/Icon';
import { RecommendationStatus } from '@/components/ui/RecommendationStatus';
import { SignalBars } from '@/components/ui/SignalBars';
import { Sparkline } from '@/components/ui/Sparkline';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { severityDisplay } from '@/lib/alerts';
import { seriesOf } from '@/lib/live';
import { getVariable } from '@/lib/variables';

const SOIL = getVariable('soil_moisture_pct');

function ConsolePreview({ devices, readings }) {
  const online = devices.filter((device) => device.online).length;
  const lastAt = readings.at(-1)?.ts;
  return (
    <>
      <StatusBadge tone={online ? 'ok' : 'off'} icon="chip" pulse={online > 0}>
        {online} de {devices.length} nodos en línea
      </StatusBadge>
      {lastAt && (
        <span className="platform-preview__text">
          Última lectura <TimeAgo value={lastAt} />
        </span>
      )}
    </>
  );
}

function NodesPreview({ device }) {
  return (
    <>
      <StatusBadge tone={device.online ? 'ok' : 'off'} pulse={device.online}>
        {device.online ? 'En línea' : 'Sin conexión'}
      </StatusBadge>
      <SignalBars rssi={device.rssi_dbm} muted={!device.online} />
    </>
  );
}

function IrrigationPreview({ device }) {
  return (
    <>
      {device.valve_open ? (
        <StatusBadge tone="info" icon="drop" pulse>
          Regando
        </StatusBadge>
      ) : (
        <StatusBadge tone="off" icon="valve">
          Válvula cerrada
        </StatusBadge>
      )}
      <StatusBadge tone="ok" icon="timer">
        Se cierra sola
      </StatusBadge>
    </>
  );
}

function AlertsPreview({ alert }) {
  if (!alert) return null;
  const severity = severityDisplay(alert.severity);
  return (
    <>
      <StatusBadge tone={severity.tone} icon={severity.icon}>
        {severity.label}
      </StatusBadge>
      <span className="platform-preview__text">{alert.title}</span>
    </>
  );
}

function AnalysisPreview({ recommendation }) {
  if (!recommendation) return null;
  return <RecommendationStatus recommended={recommendation.irrigation_recommended} />;
}

function HistoryPreview({ device, readings }) {
  return (
    <Sparkline
      values={seriesOf(readings, SOIL.key)}
      tone={SOIL.tone}
      pulseKey={readings.at(-1)?.ts}
      label={`${SOIL.label} de ${device.name}: últimas lecturas`}
    />
  );
}

function ReportsPreview() {
  return (
    <span className="platform-preview__text">
      <Icon name="printer" size={18} /> Listo para imprimir o guardar en PDF
    </span>
  );
}

/** Una muestra por página; las que dependen del nodo esperan a que haya datos. */
const PREVIEWS = {
  console: { Component: ConsolePreview, needsDevice: true },
  nodes: { Component: NodesPreview, needsDevice: true },
  irrigation: { Component: IrrigationPreview, needsDevice: true },
  alerts: { Component: AlertsPreview, needsDevice: false },
  analysis: { Component: AnalysisPreview, needsDevice: false },
  history: { Component: HistoryPreview, needsDevice: true },
  reports: { Component: ReportsPreview, needsDevice: false },
};

/**
 * Muestra de una página de trabajo dentro de su tarjeta, con el componente real de esa
 * página y los datos del simulador. Sin datos todavía, no dibuja nada.
 *
 * @param {{
 *   kind: keyof typeof PREVIEWS,
 *   devices: object[],
 *   device?: object,
 *   readings: object[],
 *   alert?: object,
 *   recommendation?: { irrigation_recommended: boolean },
 * }} props `devices` son todos los nodos; `device`, el de la muestra, y `readings`, sus
 *   últimas lecturas; `alert`, la alerta más reciente.
 */
export function PlatformPreview({ kind, ...data }) {
  const { Component, needsDevice } = PREVIEWS[kind];
  if (needsDevice && !data.device) return null;
  return (
    <span className={`platform-preview platform-preview--${kind}`}>
      <Component {...data} />
    </span>
  );
}
