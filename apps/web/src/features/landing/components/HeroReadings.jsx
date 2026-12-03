import { Icon } from '@/components/ui/Icon';
import { formatNumber } from '@/lib/format';

/** Lecturas que se muestran en la portada, en el orden de la tarjeta. */
const READINGS = [
  {
    key: 'air_temperature_c',
    label: 'Temperatura del aire',
    unit: '°C',
    icon: 'thermometer',
    tone: 'temp',
  },
  { key: 'soil_moisture_pct', label: 'Humedad del suelo', unit: '%', icon: 'drop', tone: 'soil' },
  {
    key: 'air_humidity_pct',
    label: 'Humedad del aire',
    unit: '%',
    icon: 'humidity',
    tone: 'humidity',
  },
];

/**
 * Tarjetas de vidrio sobre la foto de la portada con las lecturas del primer nodo de la finca
 * de demostración (`useDemoLive`), que cambian solas como en la consola. Mientras no llegan,
 * muestran un guion. Dicen que son de demostración para que nadie las tome por su finca.
 *
 * @param {{ devices: { name: string, latest_reading?: object | null }[] }} props
 */
export function HeroReadings({ devices }) {
  const node = devices[0];
  const reading = node?.latest_reading ?? {};

  return (
    <div className="hero-readings" aria-label="Lecturas de la finca de demostración">
      {READINGS.map((item) => {
        const value = reading[item.key];
        return (
          <div key={item.key} className={`hero-reading hero-reading--${item.tone}`}>
            <span className="hero-reading__icon">
              <Icon name={item.icon} size={22} />
            </span>
            <span className="hero-reading__text">
              <span className="hero-reading__label">{item.label}</span>
              <strong className="tabular">
                {typeof value === 'number' ? `${formatNumber(value, 1)} ${item.unit}` : '—'}
              </strong>
            </span>
          </div>
        );
      })}
      <p className="hero-readings__note">
        <span className="hero-readings__dot" aria-hidden="true" />
        {node ? `${node.name} · finca de demostración` : 'Finca de demostración'}
      </p>
    </div>
  );
}
