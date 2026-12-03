import { Icon } from '@/components/ui/Icon';
import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { selectFarm } from '@/lib/currentFarm';

/**
 * Opciones para cambiar la finca que se ve, en el menú de la finca de la barra y en el menú
 * del celular. Solo aparece si el usuario ve más de una (el administrador, o un agricultor
 * con varias asignadas).
 */
export function FarmSwitcher() {
  const { farm, farms } = useCurrentFarm();
  if (farms.length < 2) return null;

  function choose(event, farmId) {
    selectFarm(farmId);
    event.currentTarget.closest('details')?.removeAttribute('open');
  }

  return (
    <div className="menu__group" role="group" aria-labelledby="farm-switcher-title">
      <p id="farm-switcher-title" className="menu__label">
        Cambiar de finca
      </p>
      {farms.map((item) => {
        const current = item.id === farm?.id;
        return (
          <button
            key={item.id}
            type="button"
            className={current ? 'menu__item active' : 'menu__item'}
            aria-pressed={current}
            onClick={(event) => choose(event, item.id)}
          >
            <Icon name={current ? 'check' : 'trees'} size={16} />
            <span className="menu__item-text">
              {item.name}
              <span className="muted">{item.municipality}</span>
            </span>
          </button>
        );
      })}
    </div>
  );
}
