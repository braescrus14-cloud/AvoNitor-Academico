import { Icon } from '@/components/ui/Icon';

import { HERO_FEATURES } from '../content';
import { Reveal } from './Reveal';

/** Pausa entre la aparición de una tarjeta y la siguiente, en segundos. */
const STAGGER_S = 0.06;

/** Las cuatro tarjetas bajo la portada: qué hace AvoNitor, cada módulo con su color. */
export function HeroFeatures() {
  return (
    <div className="hero-features">
      {HERO_FEATURES.map((feature, index) => (
        <Reveal key={feature.title} className="hero-feature" delay={index * STAGGER_S}>
          <span className={`hero-feature__icon hero-feature__icon--${feature.tone}`}>
            <Icon name={feature.icon} size={26} />
          </span>
          <h3>{feature.title}</h3>
          <p>{feature.text}</p>
        </Reveal>
      ))}
    </div>
  );
}
