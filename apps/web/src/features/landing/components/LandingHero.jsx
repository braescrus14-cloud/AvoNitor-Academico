import { motion, useReducedMotion } from 'motion/react';
import { Link } from 'react-router';

import photoLarge from '@/assets/landing/aguacates-rama-1920.webp';
import photoSmall from '@/assets/landing/aguacates-rama-900.webp';
import { Icon } from '@/components/ui/Icon';

import { HERO_HIGHLIGHTS } from '../content';
import { HeroFeatures } from './HeroFeatures';
import { HeroReadings } from './HeroReadings';
import { HeroVideo } from './HeroVideo';

/** Cuánto sube el texto de la portada al cargar, y las lecturas tras él. */
const RISE_PX = 20;
const READINGS_DELAY_S = 0.15;
const EASE = [0.22, 1, 0.36, 1];

/**
 * Portada de la presentación: la foto de aguacates en la rama con el nombre AvoNitor, qué
 * hace, las dos entradas (a la plataforma y a la consola de demostración) y las lecturas en
 * vivo de la finca de demostración. Debajo, las cuatro tarjetas de lo que hace y el video
 * del producto real.
 *
 * La foto es de René Cadenas en Unsplash (licencia de Unsplash); el crédito está en
 * `apps/web/README.md`. Se sirve desde el repositorio para no abrir otro origen en la CSP.
 *
 * @param {{
 *   entry: { to: string, longLabel: string },
 *   devices: { name: string, latest_reading?: object | null }[],
 * }} props
 */
export function LandingHero({ entry, devices }) {
  const reduceMotion = useReducedMotion();
  const rise = (delay = 0) => ({
    initial: reduceMotion ? false : { opacity: 0, y: RISE_PX },
    animate: { opacity: 1, y: 0 },
    transition: { duration: 0.6, delay, ease: EASE },
  });

  return (
    <>
      <section className="landing-hero" aria-labelledby="hero-title">
        <img
          className="landing-hero__photo"
          src={photoLarge}
          srcSet={`${photoSmall} 900w, ${photoLarge} 1920w`}
          sizes="100vw"
          alt=""
          fetchPriority="high"
        />
        <div className="landing-hero__layout">
          <motion.div className="landing-hero__copy" {...rise()}>
            <span className="landing-hero__eyebrow">
              <Icon name="leaf" size={16} /> Monitoreo inteligente de aguacate
            </span>
            <h1 id="hero-title">AvoNitor</h1>
            <p className="landing-hero__tagline">
              Cada lote de su aguacatal, medido en vivo y regado a tiempo.
            </p>
            <p className="landing-hero__lead">
              Sensores en el campo miden el suelo y el clima, la inteligencia artificial recomienda
              cuándo regar y la plataforma abre la válvula y le avisa si algo necesita atención.
            </p>
            <div className="landing-hero__actions">
              <Link to={entry.to} className="button button--lg landing-cta">
                {entry.longLabel} <Icon name="arrowRight" size={20} />
              </Link>
              <a href="#consola" className="button button--lg landing-hero__secondary">
                <Icon name="play" size={18} /> Probar la consola
              </a>
            </div>
            <ul className="landing-hero__highlights">
              {HERO_HIGHLIGHTS.map((item) => (
                <li key={item.label}>
                  <Icon name={item.icon} size={18} /> {item.label}
                </li>
              ))}
            </ul>
          </motion.div>
          <motion.div className="landing-hero__readings" {...rise(READINGS_DELAY_S)}>
            <HeroReadings devices={devices} />
          </motion.div>
        </div>
      </section>
      <HeroFeatures />
      <div className="landing-hero__video">
        <HeroVideo />
      </div>
    </>
  );
}
