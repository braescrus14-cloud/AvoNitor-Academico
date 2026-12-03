import { getSession } from '@/lib/auth/session';

import { ConsoleDemo } from './components/ConsoleDemo';
import { FactsStrip } from './components/FactsStrip';
import { LandingFooter } from './components/LandingFooter';
import { LandingHeader } from './components/LandingHeader';
import { LandingHero } from './components/LandingHero';
import { PlatformSection } from './components/PlatformSection';
import { Reveal } from './components/Reveal';
import { SafetySection } from './components/SafetySection';
import { StepsSection } from './components/StepsSection';
import { VariablesSection } from './components/VariablesSection';
import { useDemoLive, useDemoTimeline } from './demo';
import './landing.css';
import './hero.css';
import './demo.css';
import './scene.css';
import './sections.css';
import './showcase.css';
import './variables.css';
import './day-chart.css';
import './safety.css';

/**
 * Página de presentación pública (docs/diseno/pantallas.md, sección 0): la portada con la
 * foto del aguacatal y qué es AvoNitor, el
 * video del producto real recorriendo un caso de uso y, después, la consola de la finca
 * funcionando sobre el simulador para probarla, cómo funciona, qué mide, las páginas de
 * trabajo y cómo protege el riego. No usa la API real: se ve sin sesión. Con sesión, la
 * entrada lleva a la finca. Necesita `ConsoleProvider` (lo pone `app/App.jsx`).
 */
export function LandingPage() {
  const live = useDemoLive();
  const timelineData = useDemoTimeline(live.devices);
  const entry = getSession()
    ? { to: '/', label: 'Ir a mi finca', longLabel: 'Ir a mi finca' }
    : { to: '/login', label: 'Ingresar', longLabel: 'Ingresar a la plataforma' };

  return (
    <div className="landing">
      <LandingHeader entry={entry} />

      <main>
        <LandingHero entry={entry} devices={live.devices} />
        <FactsStrip />

        <section id="consola" className="landing-demo" aria-labelledby="demo-title">
          <Reveal className="landing-demo__caption">
            <span className="eyebrow">Pruébela usted</span>
            <h2 id="demo-title">La misma consola, en sus manos.</h2>
            <p>
              Arrastre la línea de tiempo, pulse reproducir o toque una gráfica o un evento: el
              dibujo de la finca, las cifras y el registro se mueven al mismo instante. Es la
              consola de la plataforma con una finca simulada.
            </p>
          </Reveal>
          <Reveal className="landing-demo__window">
            <ConsoleDemo live={live} data={timelineData} />
          </Reveal>
        </section>

        <StepsSection />
        <VariablesSection live={live} />
        <PlatformSection live={live} alerts={timelineData.alerts} />
        <SafetySection />
      </main>

      <LandingFooter entry={entry} />
    </div>
  );
}
