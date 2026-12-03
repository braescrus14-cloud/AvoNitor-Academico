import { motion } from 'motion/react';
import { Link } from 'react-router';

import { Icon } from '@/components/ui/Icon';
import { severityDisplay } from '@/lib/alerts';

/**
 * Aviso de alertas nuevas en el panel. Toma el color de la más grave; la API ya las
 * devuelve ordenadas, así que es la primera. No se muestra si no hay alertas nuevas.
 *
 * @param {{ alerts: { severity: string, title: string }[] }} props
 */
export function ActiveAlertsBanner({ alerts }) {
  if (alerts.length === 0) return null;
  const worst = severityDisplay(alerts[0].severity);
  const text = alerts.length === 1 ? '1 alerta nueva' : `${alerts.length} alertas nuevas`;

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.98 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
    >
      <Link to="/alertas" className={`alert-banner alert-banner--${worst.tone}`}>
        <span className="alert-banner__icon">
          <Icon name={worst.icon} size={22} />
        </span>
        <span>
          <strong>
            {text} · {worst.label.toLowerCase()}
          </strong>
          <span className="alert-banner__detail">{alerts[0].title}</span>
        </span>
        <Icon name="chevronRight" />
      </Link>
    </motion.div>
  );
}
