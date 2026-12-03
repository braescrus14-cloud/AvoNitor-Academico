import { useEffect, useRef, useState } from 'react';

import { Button } from '@/components/ui/Button';
import { Icon } from '@/components/ui/Icon';

import { guideSteps } from './steps';
import './guide.css';

/**
 * Guía de primer uso: una tarjeta por paso con ícono, título y una explicación corta, y
 * botones grandes con texto («Atrás», «Siguiente», «Empezar», «Saltar la guía»). Se cierra
 * con Escape. Al abrir, el foco va al botón para avanzar, así se puede seguir con el teclado;
 * Tab no sale de la tarjeta y la página de atrás no se desplaza mientras está abierta.
 *
 * @param {{ role: string | undefined, onClose: () => void }} props
 *   `onClose` se llama al terminar o al saltarla; quien la abre decide si la recuerda.
 */
export function FirstUseGuide({ role, onClose }) {
  const steps = guideSteps(role);
  const [index, setIndex] = useState(0);
  const nextRef = useRef(null);
  const cardRef = useRef(null);
  const step = steps[index];
  const last = index === steps.length - 1;

  useEffect(() => {
    nextRef.current?.focus();
  }, [index]);

  useEffect(() => {
    const onKeyDown = (event) => {
      if (event.key === 'Escape') onClose();
      if (event.key === 'Tab') keepFocusInside(cardRef.current, event);
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  // La página de atrás no se desplaza mientras la guía está abierta.
  useEffect(() => {
    const { overflow } = document.body.style;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = overflow;
    };
  }, []);

  return (
    <div className="guide">
      <section
        ref={cardRef}
        className="guide__card"
        role="dialog"
        aria-modal="true"
        aria-labelledby="guide-title"
        aria-describedby="guide-text"
      >
        <p className="guide__count">
          Paso {index + 1} de {steps.length}
        </p>
        <span className="guide__icon" aria-hidden="true">
          <Icon name={step.icon} size={36} />
        </span>
        <h2 id="guide-title">{step.title}</h2>
        <p id="guide-text" className="guide__text">
          {step.text}
        </p>
        <ol className="guide__dots" aria-hidden="true">
          {steps.map((item, dot) => (
            <li key={item.title} className={dot === index ? 'is-active' : undefined} />
          ))}
        </ol>
        <div className="guide__actions">
          {index > 0 && (
            <Button
              variant="secondary"
              size="lg"
              icon="chevronLeft"
              onClick={() => setIndex(index - 1)}
            >
              Atrás
            </Button>
          )}
          <Button
            ref={nextRef}
            variant="primary"
            size="lg"
            iconAfter="arrowRight"
            onClick={() => (last ? onClose() : setIndex(index + 1))}
          >
            {last ? 'Empezar' : 'Siguiente'}
          </Button>
        </div>
        {!last && (
          <button type="button" className="guide__skip" onClick={onClose}>
            Saltar la guía
          </button>
        )}
      </section>
    </div>
  );
}

/**
 * Con Tab o Mayús+Tab en el primer o el último botón, el foco da la vuelta dentro de la
 * tarjeta en vez de pasar a la app que está detrás (`aria-modal`).
 *
 * @param {HTMLElement | null} card
 * @param {KeyboardEvent} event
 */
function keepFocusInside(card, event) {
  const buttons = card ? [...card.querySelectorAll('button:not([disabled])')] : [];
  if (buttons.length === 0) return;
  const first = buttons[0];
  const last = buttons.at(-1);
  const inside = card.contains(document.activeElement);
  if (event.shiftKey && (document.activeElement === first || !inside)) {
    event.preventDefault();
    last.focus();
  } else if (!event.shiftKey && (document.activeElement === last || !inside)) {
    event.preventDefault();
    first.focus();
  }
}
