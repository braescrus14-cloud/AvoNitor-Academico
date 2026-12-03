import { useEffect, useRef } from 'react';

import { DEMO_ORDER_MIN } from '../safetyTimeline';
import stationSvg from './station.svg?raw';
import {
  DROP_COUNT,
  DROP_FALL_S,
  FLOW_TURNS_PER_S,
  bladesPath,
  dropPath,
  follow,
  gaugeAngle,
  needlePath,
  stationTargets,
  timerAngle,
} from './stationLive';
import '../figure-palette.css';
import './station.css';

/** Cámara y puntos vivos que el generador dejó en el SVG (docs/marca/figuras/estacion-riego). */
const GEOMETRY = JSON.parse(stationSvg.match(/data-geometry='([^']*)'/)[1]);
/** Constantes de tiempo del seguimiento, en segundos: agujas con inercia, tierra que se seca despacio. */
const NEEDLE_TAU_S = 0.35;
const FLOW_TAU_S = 0.25;
const WET_TAU_S = 0.8;
const DRY_TAU_S = 3;
/** Opacidad máxima del agua en la ventana del flujómetro y de la mancha húmeda. */
const WATER_OPACITY = 0.35;
const WET_OPACITY = 0.45;
/** Un cuadro largo (pestaña dormida) no debe hacer saltar las agujas. */
const MAX_STEP_S = 0.1;

/** Busca las piezas vivas del SVG una sola vez. */
function partsOf(root) {
  const part = (name) => root.querySelector(`[data-part="${name}"]`);
  return {
    gauge: part('gauge-needle'),
    timer: part('timer-needle'),
    blades: part('flow-blades'),
    water: part('flow-water'),
    wet: part('wet'),
    drops: part('drops'),
    wifi: part('led-wifi'),
    relay: part('led-relay'),
    coil: [...(part('coil')?.querySelectorAll('.iso-solid') ?? [])],
  };
}

/** Escribe el estado suavizado en los atributos del SVG, sin pasar por React. */
function draw(parts, state, targets, time) {
  const { projection, gauge, timer, flow, drop } = GEOMETRY;
  parts.gauge.setAttribute('d', needlePath(gauge, gaugeAngle(state.bar, gauge), projection));
  parts.timer.setAttribute('d', needlePath(timer, timerAngle(state.minutes, timer), projection));
  parts.blades.setAttribute('d', bladesPath(flow, state.turn, projection));
  parts.water.style.opacity = String(state.flowing * WATER_OPACITY);
  parts.wet.style.opacity = String(state.wet * WET_OPACITY);
  parts.drops.style.opacity = String(state.flowing);
  [...parts.drops.children].forEach((path, index) => {
    const progress = (time / DROP_FALL_S + index / DROP_COUNT) % 1;
    path.setAttribute('d', dropPath(drop, progress, projection));
  });
  parts.wifi.dataset.state = targets.wifi;
  parts.relay.dataset.state = targets.relay;
  parts.coil.forEach((solid) => solid.toggleAttribute('data-lit', targets.relay === 'on'));
}

/** Avanza el estado suavizado `dt` segundos hacia lo que pide el guion. */
function step(state, targets, dt) {
  const flowing = follow(state.flowing, targets.flowing, dt, FLOW_TAU_S);
  return {
    bar: follow(state.bar, targets.bar, dt, NEEDLE_TAU_S),
    minutes: follow(state.minutes, targets.minutes, dt, NEEDLE_TAU_S),
    flowing,
    wet: follow(state.wet, targets.wet, dt, targets.wet > state.wet ? WET_TAU_S : DRY_TAU_S),
    turn: (state.turn + flowing * FLOW_TURNS_PER_S * dt) % 1,
  };
}

/**
 * Figura «Estación de riego» de «Riego seguro»: un banco de prueba con el nodo, la
 * electroválvula, el manómetro, el flujómetro y el aguacate, dibujado con el kit de
 * /anatomy. Sigue el guion de `safetyTimeline.js`: el LED de señal, el relé, las agujas,
 * las paletas y las gotas cuentan cada salvaguarda.
 *
 * @param {{
 *   frame: ReturnType<typeof import('../safetyTimeline').safetyFrame>,
 *   active: boolean,
 * }} props Con `active` en falso (fuera de pantalla o `prefers-reduced-motion`) se dibuja
 *   el instante quieto, sin bucle de animación.
 */
export function IrrigationStation({ frame, active }) {
  const rootRef = useRef(null);
  const targets = stationTargets(frame, DEMO_ORDER_MIN);
  const targetsRef = useRef(targets);

  useEffect(() => {
    targetsRef.current = targets;
    if (!active) draw(partsOf(rootRef.current), { ...targets, turn: 0 }, targets, 0);
  });

  useEffect(() => {
    if (!active) return undefined;
    const parts = partsOf(rootRef.current);
    let state = { ...targetsRef.current, turn: 0 };
    let last = performance.now();
    let request = 0;
    const tick = (now) => {
      const dt = Math.min(MAX_STEP_S, (now - last) / 1000);
      last = now;
      state = step(state, targetsRef.current, dt);
      draw(parts, state, targetsRef.current, now / 1000);
      request = requestAnimationFrame(tick);
    };
    request = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(request);
  }, [active]);

  return (
    <div
      ref={rootRef}
      className="safety-station anatomy-figure"
      // El SVG lo genera el repositorio (build.mjs), no llega de afuera.
      dangerouslySetInnerHTML={{ __html: stationSvg }}
    />
  );
}
