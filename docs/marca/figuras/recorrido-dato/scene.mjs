/**
 * Distribución de la maqueta «Recorrido de un dato» sobre el banco, en unidades del mundo
 * (x, y en el piso, z hacia arriba; ~1 px). Atrás a la izquierda, el bloque de tierra con el
 * nodo en su mástil y el aguacate; delante, la electroválvula con su llave de paso; atrás al
 * centro, el router y el servidor del modelo junto a la regleta; a la derecha, el celular.
 */
import { k } from '../comun/kit.mjs';

export const WIDTH = 640;
export const HEIGHT = 420;
export const AZIMUTH = 40;
export const ELEVATION = 30;

export const PLATE = { x: -186, y: -80, w: 326, d: 124, r: 9 };
export const PLATE_H = 12;
export const FOOT_H = 5;

/** Bloque de tierra en su caja de vidrio: bandeja, tierra hasta `SOIL_TOP` y marco de aluminio. */
export const SOIL = { x: -176, y: -62, w: 100, d: 72, r: 1 };
export const TRAY_H = 3;
export const SOIL_TOP = 40;
export const FRAME_TOP = 42;
/** Capas de la tierra que se ven por el vidrio: mantillo, suelo y subsuelo. */
export const STRATA = [16, 30, 37];

/** Mástil del nodo, clavado en la esquina de atrás a la derecha del bloque: no tapa el árbol. */
export const MAST = { x: SOIL.x + SOIL.w - 9, y: SOIL.y + 6, w: 5, d: 5, r: 0.6 };
export const MAST_TOP = 144;
/** Caja del nodo, en una pletina atornillada a la cara +x del mástil. */
export const BRACKET_T = 1.2;
export const ENCLOSURE = { x: MAST.x + MAST.w + BRACKET_T, y: MAST.y + MAST.d / 2 - 15, w: 13, d: 30, r: 1.6 };
export const ENCLOSURE_Z = 84;
export const ENCLOSURE_H = 30;
/** Abrigo de radiación del DHT22, colgado de un brazo sobre la caja. */
export const SHIELD = { x: ENCLOSURE.x + ENCLOSURE.w / 2 + 0.8, y: MAST.y + MAST.d / 2, r: 8 };
export const SHIELD_Z = 122;
export const SHIELD_PLATES = 6;
export const SHIELD_PITCH = 3;

/**
 * Aguacate y sondas de humedad, en la tierra. La sonda 0 (cable del prensaestopas de abajo,
 * carril de adentro) queda atrás y la 1 adelante: así sus cables no se cruzan y, en
 * pantalla, las dos cabezas no se tapan.
 */
export const TREE = [-142, -16];
export const PROBES = [
  { x: -124, y: -40 },
  { x: -106, y: -6 },
];
export const STAKE = { x: -132, y: 6 };
export const DRIPPER_Z = 46;

/** Electroválvula de riego, con el eje a lo largo de x. */
export const VALVE = { x: -112, y: 30 };
/** Altura del eje de los puertos de la válvula y de la tubería. */
export const VALVE_Z = 8;
/** Tubo vertical que trae el agua por el banco; la llave de paso va en el tramo horizontal. */
export const RISER = { x: -66, y: 30 };

/** Regleta, router y servidor, atrás al centro. */
export const STRIP = { x: -40, y: -78, w: 106, d: 8, r: 2 };
export const STRIP_H = 6;
export const ROUTER = { x: -40, y: -64, w: 38, d: 22, r: 3 };
export const ROUTER_Z = 2;
export const ROUTER_H = 7;
export const SERVER = { x: 14, y: -66, w: 30, d: 34, r: 2 };
export const SERVER_Z = 2;
export const SERVER_H = 38;

/** Base del celular, a la derecha. */
export const DOCK = { x: 104, y: -34, w: 30, d: 28, r: 3 };
export const DOCK_H = 4;

const plan = ({ x, y, w, d }, z) => k.boxCorners({ x, y, w, d }, z, z).slice(0, 4);

export const P = k.fitProjection(
  [
    ...k.boxCorners(PLATE, -PLATE_H - FOOT_H, 0),
    ...plan(SOIL, FRAME_TOP),
    [MAST.x, MAST.y, MAST_TOP + 4],
    [ENCLOSURE.x, ENCLOSURE.y, ENCLOSURE_Z + ENCLOSURE_H + 36],
    [SERVER.x + SERVER.w, SERVER.y, SERVER_Z + SERVER_H],
    [ROUTER.x, ROUTER.y, ROUTER_Z + ROUTER_H + 30],
  ],
  WIDTH,
  HEIGHT,
  { pad: 22, azimuth: AZIMUTH, elevation: ELEVATION },
);
