import { PLATFORM_FEATURES } from '../content';
import { PageCard } from './PageCard';
import { PageStage } from './PageStage';
import { Reveal } from './Reveal';
import { ShowcaseDeck } from './ShowcaseDeck';

/** Las capturas tienen más que leer que las variables: cada una se queda un poco más. */
const PAGE_AUTOPLAY_MS = 8000;

/**
 * «Páginas de trabajo»: la consola y las páginas de cada tarea, como una baraja. Cada carta,
 * en grande, muestra la captura real de la página y una muestra en vivo hecha con su
 * componente de la app.
 *
 * @param {{
 *   live: ReturnType<typeof import('../demo').useDemoLive>,
 *   alerts?: object[],
 * }} props `alerts` de la ventana de la demostración.
 */
export function PlatformSection({ live, alerts = [] }) {
  const device = live.devices.find((item) => item.online) ?? live.devices[0];
  const latestAlert = [...alerts].sort((a, b) => b.created_at.localeCompare(a.created_at))[0];
  const preview = {
    devices: live.devices,
    device,
    readings: live.readings[device?.node_id] ?? [],
    alert: latestAlert,
    recommendation: live.recommendations.find((item) => item.node_id === device?.node_id),
  };
  const items = PLATFORM_FEATURES.map((feature) => ({ ...feature, key: feature.preview }));

  return (
    <section id="plataforma" className="landing-section" aria-labelledby="platform-title">
      <Reveal className="landing-section__head">
        <span className="eyebrow">Páginas de trabajo</span>
        <h2 id="platform-title">Toda la finca en una consola, y cada tarea en su espacio.</h2>
        <p className="landing-section__lead">
          La consola reúne el mapa, la línea de tiempo y las gráficas; para regar, atender alertas o
          revisar el modelo hay pantallas completas, en el celular o en el computador. Las capturas
          son de la plataforma con la finca simulada, y la muestra «En vivo» se mueve con el
          simulador.
        </p>
      </Reveal>
      <Reveal>
        <ShowcaseDeck
          className="showcase--pages"
          label="Páginas de trabajo de AvoNitor"
          items={items}
          autoplayMs={PAGE_AUTOPLAY_MS}
          renderStage={(feature) => <PageStage feature={feature} preview={preview} />}
          renderCard={(feature) => <PageCard feature={feature} />}
        />
      </Reveal>
    </section>
  );
}
