/**
 * Carga el kit de /anatomy (iso-kit, lathe, tube y audit). No se copia al repositorio: se
 * lee de la instalación del skill, en `ANATOMY_DIR` o en `~/.claude/skills/anatomy`.
 */
import { existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

export const ANATOMY_DIR = process.env.ANATOMY_DIR ?? join(homedir(), '.claude', 'skills', 'anatomy');

if (!existsSync(join(ANATOMY_DIR, 'kit', 'iso-kit.mjs'))) {
  throw new Error(`No se encontró el kit de /anatomy en ${ANATOMY_DIR}. Defina ANATOMY_DIR.`);
}

const load = (file) => import(pathToFileURL(join(ANATOMY_DIR, file)).href);

export const k = await load('kit/iso-kit.mjs');
export const G = await load('kit/lathe.mjs');
export const T = await load('kit/tube.mjs');
export const A = await load('kit/audit.mjs');
