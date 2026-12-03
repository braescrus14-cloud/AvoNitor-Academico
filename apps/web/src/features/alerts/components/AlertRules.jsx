import { toast } from 'sonner';

import { EmptyState } from '@/components/ui/EmptyState';
import { QueryState } from '@/components/ui/QueryState';
import { useFarms } from '@/hooks/useFarms';
import { errorReason } from '@/lib/api/client';

import { useAlertRules, useUpdateAlertRule } from '../api';
import { AlertRuleRow } from './AlertRuleRow';

/**
 * Reglas con umbral que crean las alertas, en tarjetas y agrupadas por finca cuando el usuario
 * ve más de una (P-36). Van arriba de la bandeja: primero qué se vigila, luego lo que pasó. Un
 * ajuste vale para las alertas que lleguen desde ahora.
 */
export function AlertRules() {
  const rules = useAlertRules();
  const farms = useFarms();
  const updateRule = useUpdateAlertRule();
  const farmName = (farmId) => farms.data?.find((farm) => farm.id === farmId)?.name ?? farmId;

  function save(rule, changes, close) {
    updateRule.mutate(
      { id: rule.id, changes },
      {
        onSuccess: () => {
          close();
          toast.success('Regla ajustada', { description: rule.name });
        },
        onError: (error) =>
          toast.error('No se pudo ajustar la regla', { description: errorReason(error) }),
      },
    );
  }

  return (
    <section className="alert-rules" aria-labelledby="alert-rules-title">
      <header className="alert-section__head">
        <h2 id="alert-rules-title">Reglas de alerta</h2>
        {rules.data && (
          <span className="count-pill tabular">
            {rules.data.filter((rule) => rule.is_active).length} activas
          </span>
        )}
        <p className="muted">
          Qué se vigila y cuándo una lectura crea una alerta. Un ajuste vale para las alertas que
          lleguen desde ahora.
        </p>
      </header>
      <QueryState query={rules} skeleton={{ count: 2, height: 64 }}>
        {(items) => {
          if (items.length === 0) {
            return <EmptyState icon="info" message="La finca todavía no tiene reglas de alerta." />;
          }
          const byFarm = items.reduce(
            (groups, rule) => ({
              ...groups,
              [rule.farm_id]: [...(groups[rule.farm_id] ?? []), rule],
            }),
            {},
          );
          const showFarm = Object.keys(byFarm).length > 1;
          return Object.entries(byFarm).map(([farmId, farmRules]) => (
            <div key={farmId} className="alert-rules__farm">
              {showFarm && <h3>{farmName(farmId)}</h3>}
              <ul className="alert-rules__list">
                {farmRules.map((rule) => (
                  <AlertRuleRow
                    key={rule.id}
                    rule={rule}
                    isSaving={updateRule.isPending && updateRule.variables?.id === rule.id}
                    onSave={(changes, close) => save(rule, changes, close)}
                  />
                ))}
              </ul>
            </div>
          ));
        }}
      </QueryState>
    </section>
  );
}
