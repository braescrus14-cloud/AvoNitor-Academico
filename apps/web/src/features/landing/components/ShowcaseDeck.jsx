import { AnimatePresence, motion, useInView, useReducedMotion } from 'motion/react';
import { useId, useRef, useState } from 'react';

import { Icon } from '@/components/ui/Icon';

/** Cuánto se ve cada carta antes de pasar a la siguiente, si nadie la toca. */
const DEFAULT_AUTOPLAY_MS = 7000;
/** Parte de la baraja que debe verse para que avance sola. */
const VISIBLE_AMOUNT = 0.35;
const EASE = [0.22, 1, 0.36, 1];

/**
 * Baraja de la presentación: a la derecha, las cartas en miniatura apiladas; a la izquierda,
 * la carta elegida en grande. Avanza sola mientras está a la vista (la barra de la carta
 * activa marca el tiempo) y se detiene al pasar el puntero, al enfocarla o con el botón de
 * pausa. Con `prefers-reduced-motion` no avanza sola. Las cartas son pestañas: se recorren
 * con las flechas del teclado.
 *
 * @param {{
 *   label: string,
 *   items: { key: string }[],
 *   renderStage: (item: object) => import('react').ReactNode,
 *   renderCard: (item: object, active: boolean) => import('react').ReactNode,
 *   autoplayMs?: number,
 *   className?: string,
 * }} props `label` nombra la baraja para lectores de pantalla.
 */
export function ShowcaseDeck({
  label,
  items,
  renderStage,
  renderCard,
  autoplayMs = DEFAULT_AUTOPLAY_MS,
  className = '',
}) {
  const id = useId();
  const rootRef = useRef(null);
  const tabRefs = useRef([]);
  const reduceMotion = useReducedMotion();
  const inView = useInView(rootRef, { amount: VISIBLE_AMOUNT });
  const [activeIndex, setActiveIndex] = useState(0);
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  const [paused, setPaused] = useState(Boolean(reduceMotion));
  const running = inView && !hovered && !focused && !paused;
  const active = items[activeIndex];

  const next = () => setActiveIndex((index) => (index + 1) % items.length);

  function handleKeyDown(event) {
    const moves = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 };
    if (event.key in moves) {
      event.preventDefault();
      const target = (activeIndex + moves[event.key] + items.length) % items.length;
      setActiveIndex(target);
      tabRefs.current[target]?.focus();
    }
  }

  return (
    <div
      ref={rootRef}
      className={`showcase ${className}`}
      onPointerEnter={() => setHovered(true)}
      onPointerLeave={() => setHovered(false)}
      onFocus={() => setFocused(true)}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) setFocused(false);
      }}
    >
      <div
        className="showcase__stage"
        role="tabpanel"
        id={`${id}-panel`}
        aria-labelledby={`${id}-tab-${activeIndex}`}
      >
        <AnimatePresence mode="wait" initial={false}>
          <motion.div
            key={active.key}
            className="showcase__stage-card"
            initial={reduceMotion ? false : { opacity: 0, x: 80, rotateY: -14, scale: 0.94 }}
            animate={{ opacity: 1, x: 0, rotateY: 0, scale: 1 }}
            exit={reduceMotion ? undefined : { opacity: 0, x: -40, scale: 0.97 }}
            transition={{ duration: 0.45, ease: EASE }}
          >
            {renderStage(active)}
          </motion.div>
        </AnimatePresence>
      </div>

      <div className="showcase__deck">
        <div
          className="showcase__cards"
          role="tablist"
          aria-label={label}
          aria-orientation="vertical"
          onKeyDown={handleKeyDown}
        >
          {items.map((item, index) => {
            const isActive = index === activeIndex;
            return (
              <button
                key={item.key}
                ref={(node) => {
                  tabRefs.current[index] = node;
                }}
                type="button"
                role="tab"
                id={`${id}-tab-${index}`}
                aria-selected={isActive}
                aria-controls={`${id}-panel`}
                tabIndex={isActive ? 0 : -1}
                className={isActive ? 'showcase-card is-active' : 'showcase-card'}
                style={{ '--card': index, '--offset': index - activeIndex }}
                onClick={() => setActiveIndex(index)}
              >
                {renderCard(item, isActive)}
                {isActive && (
                  <span
                    key={`${item.key}-${activeIndex}`}
                    className="showcase-card__timer"
                    style={{
                      '--autoplay': `${autoplayMs}ms`,
                      animationPlayState: running ? 'running' : 'paused',
                    }}
                    onAnimationEnd={next}
                    aria-hidden="true"
                  />
                )}
              </button>
            );
          })}
        </div>
        <button
          type="button"
          className="showcase__toggle"
          onClick={() => setPaused((value) => !value)}
          aria-pressed={!paused}
        >
          <Icon name={paused ? 'play' : 'pause'} size={16} />
          {paused ? 'Pasar solas' : 'Pausar'}
        </button>
      </div>
    </div>
  );
}
