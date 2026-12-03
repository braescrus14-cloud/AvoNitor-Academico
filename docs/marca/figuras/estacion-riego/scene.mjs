/**
 * Distribución de la estación de riego sobre el banco, en unidades del mundo (x, y en el
 * piso, z hacia arriba; ~1 px). Todas las piezas leen sus medidas de aquí para que los
 * cables y la tubería aterricen en sus puertos.
 */
import { k } from '../comun/kit.mjs';

export const WIDTH = 640;
export const HEIGHT = 480;
/** Cámara: algo más alta que la de serie para ver dentro de la caja abierta del nodo. */
export const AZIMUTH = 40;
export const ELEVATION = 34;

export const PLATE = { x: -172, y: -74, w: 334, d: 134, r: 9 };
export const PLATE_H = 12;
export const FOOT_H = 5;

/** Caja estanca del nodo, sin tapa: piso de 3 y paredes de 3 hasta `BOX_TOP`. */
export const BOX = { x: -150, y: -62, w: 96, d: 72, r: 1.2 };
export const BOX_FLOOR = 3;
export const BOX_WALL = 3;
export const BOX_TOP = 26;
/** Placa de montaje y altura de las tarjetas sobre sus separadores. */
export const BACKPLATE_TOP = 4.2;
export const STANDOFF_H = 4;
export const PCB_T = 1.6;
export const PCB_Z = BACKPLATE_TOP + STANDOFF_H;
export const PCB_TOP = PCB_Z + PCB_T;

/** ESP32 DevKit (52 × 27) y módulo de relé de un canal (40 × 22). */
export const ESP = { x: -136, y: -52, w: 52, d: 27, r: 1 };
export const RELAY = { x: -136, y: -18, w: 40, d: 20, r: 1 };
/** Placa de montaje: libra las torretas de las esquinas (radio `BOSS_R`). */
export const BACKPLATE = { x: -139.5, y: -55, w: 75, d: 58, r: 1.5 };
export const BOSS_R = 3.2;

/** Prensaestopas en la pared derecha de la caja (x = cara exterior), a la altura `GLAND_Z`. */
export const WALL_X = BOX.x + BOX.w;
export const GLAND_Z = 10;
export const GLAND = { timer: -48, probe: -30, valve: -10 };
/** Fuente de 12 V entre la caja y la línea; su cable entra por la pared delantera de la caja. */
export const PSU = { x: -122, y: 17, w: 32, d: 12, r: 2 };
export const PSU_H = 9;
export const POWER_GLAND_X = -132;

/** Línea de agua: tubo principal de radio `PIPE_R` a lo largo de x. */
export const LINE_Y = 40;
export const LINE_Z = 11;
export const PIPE_R = 3;
export const LINE_FROM = -166;
export const LINE_TO = 48;
/** Centro de cada accesorio sobre la línea (x). */
export const AT = {
  union: LINE_FROM + 2,
  ball: -146,
  filter: -118,
  gauge: -92,
  solenoid: -38,
  flow: 2,
  reducer: 52,
};
/** Abrazaderas que sostienen el tubo sobre el banco. */
export const CLAMPS = [-101, -75, 26, 40];

/** Maceta con el aguacate, la estaca del gotero y la sonda de humedad. */
export const POT = { x: 118, y: -4 };
export const POT_H = 30;
export const SOIL_Z = 27;
export const STAKE = { x: 104, y: 6 };
/** Altura del gotero sobre la estaca: la entrada del tubo y la boquilla de la gota. */
export const DRIPPER_Z = 46;
export const PROBE = { x: 106, y: -18 };

/** Temporizador de cuadrante: muestra lo que falta de la orden de riego. */
export const TIMER = { x: 4, y: -48 };
export const TIMER_R = 16;
export const TIMER_Z = 6;
export const TIMER_TOP = TIMER_Z + 11;
/** El cuadrante da la vuelta en `TIMER_SPAN_MIN` minutos, como un temporizador de cocina. */
export const TIMER_SPAN_MIN = 12;

export const P = k.fitProjection(
  [
    ...k.boxCorners(PLATE, -PLATE_H - FOOT_H, 0),
    [POT.x, POT.y, 104],
    [BOX.x, BOX.y, BOX_TOP],
    [AT.solenoid, LINE_Y, 40],
  ],
  WIDTH,
  HEIGHT,
  { pad: 26, azimuth: AZIMUTH, elevation: ELEVATION },
);
