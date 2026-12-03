import { animate, useInView, useMotionValue, useReducedMotion } from 'motion/react';
import { lazy, Suspense, useEffect, useRef, useState } from 'react';

import { Icon } from '@/components/ui/Icon';

import { STEPS } from '../content';
import { nextStep, STEP_INTERVAL_MS } from '../flow';

/** La maqueta pesa: se descarga aparte, cuando la página ya se ve. */
const FlowDiagram = lazy(() =>
  import('./FlowDiagram').then((module) => ({ default: module.FlowDiagram })),
);

/** Viaje del pulso entre dos estaciones, en segundos. */
const PULSE_TRAVEL_S = 1.2;

/**
 * «Cómo funciona»: los cuatro pasos de un dato, del nodo a la válvula y a la alerta. Mientras
 * la sección se ve, el pulso recorre el diagrama solo y cada paso se enciende cuando el dato
 * llega a su estación; tocar un paso salta a él y detiene el recorrido. La sección ya no se
 * queda fija al bajar: antes ocupaba varias pantallas y estorbaba el desplazamiento.
 */
export function StepsSection() {
  const sectionRef = useRef(null);
  const [activeIndex, setActiveIndex] = useState(0);
  const [autoplay, setAutoplay] = useState(true);
  const inView = useInView(sectionRef, { amount: 0.4 });
  const reduceMotion = useReducedMotion();
  const position = useMotionValue(0);

  useEffect(() => {
    if (!autoplay || !inView || reduceMotion) return undefined;
    const timer = setInterval(
      () => setActiveIndex((index) => nextStep(index, STEPS.length)),
      STEP_INTERVAL_MS,
    );
    return () => clearInterval(timer);
  }, [autoplay, inView, reduceMotion]);

  useEffect(() => {
    // Hacia atrás (al volver al primer paso o al tocar uno anterior) el pulso salta: recorrer
    // la ruta al revés parecería un dato que vuelve al sensor.
    if (reduceMotion || activeIndex < position.get()) {
      position.jump(activeIndex);
      return undefined;
    }
    const controls = animate(position, activeIndex, {
      duration: PULSE_TRAVEL_S,
      ease: [0.22, 1, 0.36, 1],
    });
    return () => controls.stop();
  }, [activeIndex, position, reduceMotion]);

  function pickStep(index) {
    setAutoplay(false);
    setActiveIndex(index);
  }

  return (
    <section
      id="como-funciona"
      ref={sectionRef}
      className="landing-flow"
      aria-labelledby="steps-title"
    >
      <div className="landing-flow__layout">
        <div className="landing-flow__copy">
          <div className="landing-flow__head">
            <span className="eyebrow">Cómo funciona</span>
            <h2 id="steps-title">Del sensor a la válvula, sin que usted tenga que estar ahí.</h2>
          </div>
          <ol className="flow-steps">
            {STEPS.map((step, index) => (
              <li key={step.title}>
                <button
                  type="button"
                  className={index === activeIndex ? 'flow-step is-active' : 'flow-step'}
                  aria-current={index === activeIndex ? 'step' : undefined}
                  onClick={() => pickStep(index)}
                >
                  <span className="flow-step__number tabular">
                    {String(index + 1).padStart(2, '0')}
                  </span>
                  <span className="flow-step__icon">
                    <Icon name={step.icon} size={22} />
                  </span>
                  <span className="flow-step__body">
                    <strong>{step.title}</strong>
                    <span className="flow-step__text">{step.text}</span>
                  </span>
                </button>
              </li>
            ))}
          </ol>
        </div>
        <Suspense fallback={<div className="flow-diagram flow-diagram--loading" />}>
          <FlowDiagram steps={STEPS} activeIndex={activeIndex} position={position} />
        </Suspense>
      </div>
    </section>
  );
}
