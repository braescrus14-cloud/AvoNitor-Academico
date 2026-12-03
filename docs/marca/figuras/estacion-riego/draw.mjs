/**
 * Ayudantes de dibujo de la estación de riego, con su cámara (ver `comun/drawing.mjs`).
 */
import { drawing } from '../comun/drawing.mjs';
import { P } from './scene.mjs';

export const { R, V, KS, at, S, Ln, Dots, path3, frameX, frameY, frameZ, frameNegY, put, slab, post, turned, disc, ball, tube } = drawing(P, 'station');
