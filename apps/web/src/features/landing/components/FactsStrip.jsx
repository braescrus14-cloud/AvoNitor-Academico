import { FACTS } from '../content';
import { Reveal } from './Reveal';

/** Pausa entre la aparición de una cifra y la siguiente, en segundos. */
const STAGGER_S = 0.06;

/** Franja de cifras del sistema bajo la consola; todas salen de constantes del código. */
export function FactsStrip() {
  return (
    <dl className="landing-facts">
      {FACTS.map((fact, index) => (
        <Reveal key={fact.label} className="landing-fact" delay={index * STAGGER_S}>
          <dt className="tabular">{fact.value}</dt>
          <dd>{fact.label}</dd>
        </Reveal>
      ))}
    </dl>
  );
}
