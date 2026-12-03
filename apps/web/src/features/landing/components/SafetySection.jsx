import { useInView, useReducedMotion } from 'motion/react';
import { lazy, Suspense, useEffect, useRef, useState } from 'react';

import { Icon } from '@/components/ui/Icon';
import { StatusBadge } from '@/components/ui/StatusBadge';

import { SAFEGUARDS } from '../content';
import { DEMO_ORDER_MIN, SAFETY_LOOP_S, safetyFrame } from '../safetyTimeline';
import { Reveal } from './Reveal';
import { ValveTimer } from './ValveTimer';

const IrrigationStation = lazy(() =>
  import('../safety/IrrigationStation').then((module) => ({ default: module.IrrigationStation })),
);

/** Cada cuánto se avanza el guion de la escena; la animación fina la hace la figura. */
const TICK_MS = 100;
/** La figura empieza a cargar un poco antes de que la sección entre a la pantalla. */
const PRELOAD_MARGIN = '400px 0px';
/** Instante del guion que se muestra quieto con `prefers-reduced-motion`: ya protegido. */
const STILL_AT_S = SAFETY_LOOP_S - 0.5;

/** Minutos y segundos que faltan de la orden de ejemplo (tiempo de la escena). */
function remainingLabel(remaining) {
  const totalS = Math.round(remaining * DEMO_ORDER_MIN * 60);
  return `${Math.floor(totalS / 60)}:${String(totalS % 60).padStart(2, '0')}`;
}

/**
 * «Riego seguro»: las salvaguardas del relé, que viven en el nodo y no dependen de la
 * aplicación ni de la señal. Cada una se demuestra en un banco de prueba dibujado (nodo,
 * electroválvula, manómetro y aguacate) que pasa solo de una a otra; tocar una la deja
 * repitiéndose.
 */
export function SafetySection() {
  const stageRef = useRef(null);
  const reduceMotion = useReducedMotion();
  const near = useInView(stageRef, { once: true, margin: PRELOAD_MARGIN });
  const visible = useInView(stageRef);
  const [scenarioIndex, setScenarioIndex] = useState(0);
  const [pinned, setPinned] = useState(false);
  const [elapsed, setElapsed] = useState(reduceMotion ? STILL_AT_S : 0);
  const safeguard = SAFEGUARDS[scenarioIndex];
  const frame = safetyFrame(safeguard.scenario, elapsed);

  useEffect(() => {
    if (!visible || reduceMotion) return undefined;
    const startedAt = performance.now();
    const timer = setInterval(() => {
      const seconds = (performance.now() - startedAt) / 1000;
      if (seconds >= SAFETY_LOOP_S && !pinned) {
        setScenarioIndex((index) => (index + 1) % SAFEGUARDS.length);
        setElapsed(0);
        return;
      }
      setElapsed(seconds % SAFETY_LOOP_S);
    }, TICK_MS);
    return () => clearInterval(timer);
  }, [visible, reduceMotion, pinned, scenarioIndex]);

  function choose(index) {
    setScenarioIndex(index);
    setPinned(true);
    setElapsed(reduceMotion ? STILL_AT_S : 0);
  }

  return (
    <section id="riego-seguro" className="landing-section" aria-labelledby="safety-title">
      <Reveal className="landing-safety">
        <div className="landing-safety__copy">
          <span className="eyebrow">Riego seguro</span>
          <h2 id="safety-title">La válvula nunca se queda abierta.</h2>
          <p className="landing-section__lead">
            Las protecciones viven en el nodo, no en la aplicación: funcionan aunque se caiga la
            señal o se cierre el celular. Elija una para verla en acción.
          </p>
          <div className="safety-options" role="group" aria-label="Protecciones del riego">
            {SAFEGUARDS.map((item, index) => (
              <button
                key={item.scenario}
                type="button"
                className={index === scenarioIndex ? 'safety-option is-active' : 'safety-option'}
                aria-pressed={index === scenarioIndex}
                onClick={() => choose(index)}
              >
                <span className="safety-option__icon">
                  <Icon name={item.icon} size={20} />
                </span>
                <span className="safety-option__body">
                  <strong>{item.title}</strong>
                  <span>{item.text}</span>
                </span>
                {index === scenarioIndex && !pinned && !reduceMotion && (
                  <span
                    key={`${item.scenario}-${scenarioIndex}`}
                    className="safety-option__timer"
                    style={{ '--loop': `${SAFETY_LOOP_S}s` }}
                    aria-hidden="true"
                  />
                )}
              </button>
            ))}
          </div>
        </div>

        <div ref={stageRef} className="safety-stage">
          {near ? (
            <Suspense fallback={<ValveTimer />}>
              <IrrigationStation frame={frame} active={visible && !reduceMotion} />
            </Suspense>
          ) : (
            <ValveTimer />
          )}
          <div className="safety-stage__hud">
            <StatusBadge
              tone={frame.valveOpen ? 'info' : frame.online ? 'ok' : 'danger'}
              icon={frame.valveOpen ? 'drop' : frame.online ? 'valve' : 'wifiOff'}
              pulse={frame.valveOpen}
            >
              {frame.valveOpen ? 'Válvula abierta' : 'Válvula cerrada'}
            </StatusBadge>
            <p className="safety-stage__message">{frame.message}</p>
            {frame.remaining !== null && (
              <span className="safety-stage__countdown tabular">
                <Icon name="timer" size={16} /> Quedan {remainingLabel(frame.remaining)}
              </span>
            )}
          </div>
          <span className="safety-stage__note">Simulación con el tiempo acelerado</span>
        </div>
      </Reveal>
    </section>
  );
}
