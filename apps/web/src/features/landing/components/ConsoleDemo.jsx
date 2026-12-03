import { ConsoleView } from '@/components/ui/ConsoleView';
import { EventLog } from '@/components/ui/EventLog';
import { LiveIndicator } from '@/components/ui/LiveIndicator';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { useConsole } from '@/hooks/useConsole';
import { soilChart, temperatureChart, waterChart } from '@/lib/consoleCharts';
import { formatDateTime } from '@/lib/format';

import { DemoInspector } from './DemoInspector';
import { StageCards } from './StageCards';
import { DemoFarmScene } from './DemoFarmScene';

/**
 * Ventana con la consola de la finca funcionando sobre el simulador: la ilustración hace de
 * mapa, y el panel lateral, la línea de tiempo, las gráficas y el registro son los de la
 * app. Arrastrar o reproducir la línea de tiempo cambia el dibujo, las cifras y los eventos.
 *
 * @param {{
 *   live: ReturnType<typeof import('../demo').useDemoLive>,
 *   data: ReturnType<typeof import('../demo').useDemoTimeline>,
 * }} props
 */
export function ConsoleDemo({ live, data }) {
  const { timeline } = useConsole();
  const featured = live.devices.find((device) => device.online) ?? live.devices[0];
  const featuredRecommendation = live.recommendations.find(
    (item) => item.node_id === featured?.node_id,
  );

  return (
    <div className="demo-console">
      <div className="demo-console__bar">
        <span className="demo-console__dots" aria-hidden="true">
          <i />
          <i />
          <i />
        </span>
        <strong>Centro de control</strong>
        <StatusBadge tone="info" icon="sparkles">
          Demostración · datos simulados
        </StatusBadge>
        <LiveIndicator
          className="demo-console__live"
          updatedAt={live.updatedAt}
          isError={live.isError}
        />
      </div>

      <div className="demo-console__body">
        <div className="demo-console__stage">
          <DemoFarmScene
            nodes={data.snapshots}
            pulseKey={timeline.live ? live.updatedAt : undefined}
          />
          {timeline.live ? (
            <StageCards
              device={featured}
              readings={live.readings[featured?.node_id] ?? []}
              recommendation={featuredRecommendation}
              updatedAt={live.updatedAt}
              isError={live.isError}
            />
          ) : (
            <span className="demo-console__replay">
              <StatusBadge tone="warning" icon="history">
                Repasando · {formatDateTime(new Date(timeline.at).toISOString())}
              </StatusBadge>
            </span>
          )}
        </div>
        <ConsoleView
          label="Panel de la finca de demostración"
          inspector={<DemoInspector data={data} recommendations={live.recommendations} />}
          timeline={{ from: data.from, to: data.to, events: data.events }}
          charts={[soilChart(data), temperatureChart(data), waterChart(data)]}
          log={<EventLog title="Eventos clave" events={data.events} />}
        />
      </div>
    </div>
  );
}
