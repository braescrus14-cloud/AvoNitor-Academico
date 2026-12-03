import { KeyValueList } from '@/components/ui/KeyValueList';
import { PanelSection } from '@/components/ui/PanelSection';
import { StatGrid } from '@/components/ui/StatGrid';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { formatNumber } from '@/lib/format';

const average = (values) => {
  const numbers = values.filter((value) => typeof value === 'number');
  return numbers.length ? numbers.reduce((sum, value) => sum + value, 0) / numbers.length : null;
};

/**
 * Pestaña «Clima»: el pronóstico del día que usa el modelo (Open-Meteo) y el aire que miden
 * los nodos en el instante que se mira.
 *
 * @param {{
 *   weather?: { precipitation_mm: number, precipitation_probability_pct: number, fetched_at: string },
 *   snapshots: ReturnType<typeof import('@/lib/timeline').nodeSnapshots>,
 *   isError: boolean,
 * }} props
 */
export function WeatherPanel({ weather, snapshots, isError }) {
  const temp = average(snapshots.map((item) => item.temp));
  const humidity = average(snapshots.map((item) => item.humidity));

  return (
    <>
      <PanelSection title="Lluvia" meta="Open-Meteo">
        {isError && <p className="muted">No se pudo consultar el clima.</p>}
        {weather && (
          <>
            <StatGrid
              items={[
                {
                  label: 'Lluvia',
                  value: formatNumber(weather.precipitation_probability_pct),
                  unit: '%',
                  note: 'prob. próximas 12 h',
                  tone: 'humidity',
                },
                {
                  label: 'Llovió',
                  value: formatNumber(weather.precipitation_mm, 1),
                  unit: 'mm',
                  note: 'últimas 24 h',
                },
              ]}
            />
            <p className="muted panel-note">
              Actualizado <TimeAgo value={weather.fetched_at} />
            </p>
          </>
        )}
      </PanelSection>
      <PanelSection title="Aire en la finca" meta="Promedio de los nodos">
        <StatGrid
          items={[
            {
              label: 'Temperatura',
              value: temp === null ? null : formatNumber(temp, 1),
              unit: '°C',
              tone: 'temp',
            },
            {
              label: 'Humedad',
              value: humidity === null ? null : formatNumber(humidity, 0),
              unit: '%',
              tone: 'humidity',
            },
          ]}
        />
        <KeyValueList
          items={snapshots.map((item) => ({
            label: item.name,
            value:
              typeof item.temp === 'number'
                ? `${formatNumber(item.temp, 1)} °C · ${formatNumber(item.humidity, 0)} %`
                : 'Sin dato',
          }))}
        />
      </PanelSection>
    </>
  );
}
