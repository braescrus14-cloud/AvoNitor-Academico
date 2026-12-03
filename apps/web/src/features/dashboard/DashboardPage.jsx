import { useState } from 'react';

import { ConsoleView } from '@/components/ui/ConsoleView';
import { EventLog } from '@/components/ui/EventLog';
import { PanelSection } from '@/components/ui/PanelSection';
import { Tabs } from '@/components/ui/Tabs';
import { useAlerts } from '@/hooks/useAlerts';
import { useConsoleData } from '@/hooks/useConsoleData';
import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { useLatestRecommendations } from '@/hooks/useLatestRecommendations';
import { useModelInfo } from '@/hooks/useModelInfo';
import { useWeatherToday } from '@/hooks/useWeatherToday';
import { countAlertsByNode } from '@/lib/alerts';
import { soilChart, temperatureChart, waterChart } from '@/lib/consoleCharts';

import { FarmOverview } from './components/FarmOverview';
import { LayerList } from './components/LayerList';
import { WeatherPanel } from './components/WeatherPanel';
import './finca.css';

const NEW_ALERTS = ['new'];
const TABS = [
  { value: 'overview', label: 'Resumen' },
  { value: 'layers', label: 'Capas' },
  { value: 'weather', label: 'Clima' },
];

/**
 * Pestaña «Finca» de la consola (docs/diseno/pantallas.md, sección 2): el mapa 3D con el
 * panel de resumen, capas y clima, y abajo la línea de tiempo con la humedad del suelo por
 * nodo, la temperatura y el agua aplicada, más los eventos clave. Todo sigue el instante de
 * la línea de tiempo: en vivo o reproduciendo las últimas 24 h o 7 días.
 */
export function DashboardPage() {
  const consoleData = useConsoleData();
  const [tab, setTab] = useState('overview');
  const { farm } = useCurrentFarm();
  const newAlerts = useAlerts(NEW_ALERTS);
  const recommendations = useLatestRecommendations();
  const model = useModelInfo();
  const weather = useWeatherToday();
  const { data, layers, toggleLayer, setLayerOpacity } = consoleData;
  const alertCounts = countAlertsByNode(newAlerts.data);

  return (
    <ConsoleView
      label="Finca"
      timeline={data}
      charts={[soilChart(data), temperatureChart(data), waterChart(data)]}
      log={<EventLog title="Eventos clave" events={data.events} />}
      inspector={
        <>
          <Tabs label="Panel de la finca" tabs={TABS} value={tab} onChange={setTab} />
          {tab === 'overview' && (
            <FarmOverview
              farm={farm}
              consoleData={consoleData}
              newAlerts={newAlerts.data}
              alertCounts={alertCounts}
              recommendations={recommendations.data}
              nextRunAt={model.data?.next_run_at}
            />
          )}
          {tab === 'layers' && (
            <PanelSection title="Capas del mapa">
              <LayerList layers={layers} onToggle={toggleLayer} onOpacity={setLayerOpacity} />
            </PanelSection>
          )}
          {tab === 'weather' && (
            <WeatherPanel
              weather={weather.data}
              snapshots={consoleData.snapshots}
              isError={weather.isError}
            />
          )}
        </>
      }
    />
  );
}
