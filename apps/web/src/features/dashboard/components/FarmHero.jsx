import { AnimatePresence, motion } from 'motion/react';
import { Link } from 'react-router';

import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { Card } from '@/components/ui/Card';
import { Icon } from '@/components/ui/Icon';
import { getSession } from '@/lib/auth/session';
import { formatLongDate, greetingFor } from '@/lib/format';
import { LIVE_REFRESH_MS } from '@/lib/live';

import { LiveClock } from './LiveClock';

const formatCount = (value) => String(Math.round(value));

/**
 * Parte del día: saludo, finca, reloj y un resumen en vivo de lo que el agricultor debe
 * saber al abrir la app. Las cifras se deslizan cuando cambian (un nodo que vuelve, una
 * válvula que se abre). Solo cuenta datos que llegan de la API; no decide nada.
 *
 * @param {{
 *   farm?: { name: string, municipality: string },
 *   devices: { online: boolean, valve_open: boolean }[],
 *   newAlertCount: number,
 *   recommendedNodeNames: string[],
 * }} props `recommendedNodeNames`: nodos cuya última recomendación es regar.
 */
export function FarmHero({ farm, devices, newAlertCount, recommendedNodeNames }) {
  const now = new Date();
  const firstName = getSession()?.user?.name?.split(' ')[0];
  const online = devices.filter((device) => device.online).length;
  const openValves = devices.filter((device) => device.valve_open).length;

  const stats = [
    {
      icon: 'wifi',
      value: online,
      suffix: `/${devices.length}`,
      label: 'nodos en línea',
    },
    {
      icon: 'drop',
      value: openValves,
      label: openValves === 1 ? 'válvula abierta' : 'válvulas abiertas',
      active: openValves > 0,
    },
    {
      icon: 'bell',
      value: newAlertCount,
      label: newAlertCount === 1 ? 'alerta nueva' : 'alertas nuevas',
      active: newAlertCount > 0,
    },
  ];

  return (
    <Card variant="hero" className="farm-hero">
      <svg className="farm-hero__rows" viewBox="0 0 400 200" aria-hidden="true">
        {Array.from({ length: 9 }, (_, index) => (
          <path
            key={index}
            d={`M-20 ${40 + index * 22} Q 200 ${index * 22 - 10} 420 ${60 + index * 22}`}
          />
        ))}
      </svg>

      <div className="farm-hero__intro">
        <span className="eyebrow">{formatLongDate(now)}</span>
        <h1>
          {greetingFor(now)}
          {firstName && `, ${firstName}`}
        </h1>
        {farm && (
          <p className="farm-hero__farm">
            <Icon name="pin" size={16} /> {farm.name} · {farm.municipality}
          </p>
        )}
      </div>

      <div className="farm-hero__clock">
        <LiveClock />
        <span>
          <Icon name="live" size={14} /> Datos en vivo · cada {LIVE_REFRESH_MS / 1000} s
        </span>
      </div>

      <ul className="farm-hero__stats">
        {stats.map((stat) => (
          <li key={stat.label} className={stat.active ? 'is-active' : undefined}>
            <Icon name={stat.icon} size={18} />
            <strong className="tabular">
              <AnimatedNumber value={stat.value} format={formatCount} />
              {stat.suffix}
            </strong>
            <span>{stat.label}</span>
          </li>
        ))}
      </ul>

      <AnimatePresence initial={false}>
        {recommendedNodeNames.length > 0 && (
          <motion.div
            className="farm-hero__cta-wrap"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
          >
            <Link to="/riego" className="farm-hero__cta">
              <span className="farm-hero__cta-icon">
                <Icon name="drop" size={22} />
              </span>
              <span>
                <strong>Riego recomendado</strong>
                <span>El modelo sugiere regar {recommendedNodeNames.join(' y ')}</span>
              </span>
              <Icon name="arrowRight" size={20} />
            </Link>
          </motion.div>
        )}
      </AnimatePresence>
    </Card>
  );
}
