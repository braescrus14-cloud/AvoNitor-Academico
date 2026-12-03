import { Card } from '@/components/ui/Card';
import { Icon } from '@/components/ui/Icon';
import { RadialGauge } from '@/components/ui/RadialGauge';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { formatNumber, formatTime } from '@/lib/format';

/**
 * Clima del día: solo las dos variables de Open-Meteo que usa el modelo de riego. La
 * probabilidad de lluvia ya es un porcentaje, así que se dibuja directo en el medidor.
 *
 * @param {{ weather: { precipitation_mm: number, precipitation_probability_pct: number, fetched_at: string } }} props
 */
export function WeatherCard({ weather }) {
  const probability = weather.precipitation_probability_pct;

  return (
    <Card eyebrow="Open-Meteo" title="Clima de hoy" className="weather-card">
      <div className="weather-card__body">
        <RadialGauge
          pct={probability}
          tone="humidity"
          size={104}
          label={`Probabilidad de lluvia: ${probability} %`}
        >
          <span className="weather-card__pct tabular">
            {formatNumber(probability)}
            <small>%</small>
          </span>
        </RadialGauge>
        <div className="stack-sm">
          <p className="weather-card__line">
            <Icon name="rain" size={18} /> Probabilidad de lluvia en las próximas 12 h
          </p>
          <p className="weather-card__rain">
            <strong className="tabular">
              {formatNumber(weather.precipitation_mm, 1) ?? '—'} mm
            </strong>
            llovieron en las últimas 24 h
          </p>
        </div>
      </div>
      <p className="muted">
        Actualizado <TimeAgo value={weather.fetched_at} /> · a las {formatTime(weather.fetched_at)}
      </p>
    </Card>
  );
}
