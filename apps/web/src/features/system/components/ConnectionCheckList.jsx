import { Card } from '@/components/ui/Card';
import { Icon } from '@/components/ui/Icon';
import { QueryState } from '@/components/ui/QueryState';

const STEP_ICON = { ok: 'checkCircle', waiting: 'clock', problem: 'alert' };
const STEP_WORD = { ok: 'Listo', waiting: 'Esperando', problem: 'Revisar' };

const SUMMARY = {
  ok: { tone: 'ok', text: 'El nodo quedó conectado y enviando datos.' },
  waiting: { tone: 'info', text: 'Esperando al nodo. Esta lista se actualiza cada 5 s.' },
  problem: { tone: 'danger', text: 'Algo falló: el paso en rojo dice qué revisar.' },
};

/**
 * Prueba en vivo de un nodo (`GET /devices/{id}/connection-check`): un resumen y cada paso con
 * su estado en ícono y palabra (nunca solo color) y qué hacer si no está bien.
 *
 * @param {{ query: import('@tanstack/react-query').UseQueryResult }} props
 */
export function ConnectionCheckList({ query }) {
  return (
    <QueryState query={query} skeleton={{ count: 4, height: 56 }}>
      {(check) => (
        <>
          <Card variant="soft" tone={SUMMARY[check.status].tone} as="div">
            <p className="connect-summary" role="status">
              <Icon name={STEP_ICON[check.status]} size={20} />
              {SUMMARY[check.status].text}
            </p>
          </Card>
          <ul className="connect-checks">
            {check.steps.map((step) => (
              <li key={step.key} className={`connect-check connect-check--${step.status}`}>
                <Icon name={STEP_ICON[step.status]} size={20} />
                <div>
                  <strong>
                    {step.label} · <span>{STEP_WORD[step.status]}</span>
                  </strong>
                  <p>{step.detail}</p>
                </div>
              </li>
            ))}
          </ul>
        </>
      )}
    </QueryState>
  );
}
