import { Icon } from './Icon';

/**
 * Resultado del modelo de riego como lo pide la guía visual: texto explícito e ícono
 * distinto en cada caso, sin depender de rojo/verde.
 *
 * @param {{ recommended: boolean, size?: 'md' | 'lg' }} props
 */
export function RecommendationStatus({ recommended, size = 'md' }) {
  return (
    <p
      className={`recommendation recommendation--${recommended ? 'yes' : 'no'} recommendation--${size}`}
    >
      <span className="recommendation__icon">
        <Icon name={recommended ? 'drop' : 'dropOff'} size={size === 'lg' ? 26 : 20} />
      </span>
      {recommended ? 'Riego recomendado' : 'Sin riego recomendado'}
    </p>
  );
}
