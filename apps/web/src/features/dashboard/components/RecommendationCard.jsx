import { AnimatePresence, motion } from 'motion/react';
import { Link } from 'react-router';

import { Card } from '@/components/ui/Card';
import { Icon } from '@/components/ui/Icon';
import { NextRunCountdown } from '@/components/ui/NextRunCountdown';
import { RecommendationStatus } from '@/components/ui/RecommendationStatus';
import { TimeAgo } from '@/components/ui/TimeAgo';

/**
 * Última recomendación del modelo para cada nodo, con la cuenta regresiva hasta el próximo
 * análisis programado y acceso directo a la pantalla de riego. Cuando llega una
 * recomendación nueva, la fila entra con una animación.
 *
 * @param {{
 *   recommendations: { id: number, node_id: string, irrigation_recommended: boolean, created_at: string }[],
 *   nodeNames: Record<string, string>,
 *   nextRunAt?: string,
 * }} props `nextRunAt` es `next_run_at` de `GET /analysis/model`.
 */
export function RecommendationCard({ recommendations, nodeNames, nextRunAt }) {
  return (
    <Card
      eyebrow="Modelo de riego"
      title="Recomendaciones"
      action={
        <Link to="/riego" className="link-action">
          Ir a riego <Icon name="arrowRight" size={16} />
        </Link>
      }
    >
      {recommendations.length === 0 ? (
        <p className="muted">El modelo aún no ha generado recomendaciones.</p>
      ) : (
        <ul className="list">
          <AnimatePresence initial={false} mode="popLayout">
            {recommendations.map((item) => (
              <motion.li
                key={item.id}
                className="stack-sm"
                initial={{ opacity: 0, x: -12 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0 }}
              >
                <RecommendationStatus recommended={item.irrigation_recommended} />
                <p className="muted">
                  {nodeNames[item.node_id] ?? item.node_id} · <TimeAgo value={item.created_at} />
                </p>
              </motion.li>
            ))}
          </AnimatePresence>
        </ul>
      )}
      <NextRunCountdown nextRunAt={nextRunAt} />
    </Card>
  );
}
