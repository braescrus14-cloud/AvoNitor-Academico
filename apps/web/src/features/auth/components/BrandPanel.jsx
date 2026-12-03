import { Icon } from '@/components/ui/Icon';
import { Logo } from '@/components/ui/Logo';

/** Lo que hace el sistema hoy, en las palabras del agricultor (docs/diseno/README.md). */
const FEATURES = [
  { icon: 'sprout', text: 'Humedad del suelo, temperatura, humedad del aire y luz de cada nodo' },
  { icon: 'drop', text: 'Recomendación de riego y control de la válvula con tiempo seguro' },
  { icon: 'bell', text: 'Alertas cuando un nodo se desconecta o algo requiere atención' },
];

/**
 * Panel de marca del inicio de sesión: verde noche con surcos, el nombre y lo que hace la
 * plataforma. Solo se ve en pantallas anchas; en celular el formulario va primero.
 */
export function BrandPanel() {
  return (
    <aside className="brand-panel">
      <svg className="brand-panel__rows" viewBox="0 0 400 600" aria-hidden="true">
        {Array.from({ length: 14 }, (_, index) => (
          <path
            key={index}
            d={`M -40 ${index * 46} Q 200 ${index * 46 - 70} 440 ${index * 46 + 30}`}
          />
        ))}
      </svg>
      <Logo size={56} onDark />
      <div className="brand-panel__copy">
        <h2>Su cultivo, medido y regado a tiempo.</h2>
        <ul>
          {FEATURES.map((feature) => (
            <li key={feature.text}>
              <span>
                <Icon name={feature.icon} size={18} />
              </span>
              {feature.text}
            </li>
          ))}
        </ul>
      </div>
      <p className="brand-panel__foot">Monitoreo inteligente de cultivos · CIAI</p>
    </aside>
  );
}
