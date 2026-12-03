import react from '@vitejs/plugin-react';
import { Buffer } from 'node:buffer';
import { fileURLToPath, URL } from 'node:url';
import { defineConfig } from 'vite';

/**
 * Ningún archivo del paquete inicial pasa de 500 kB minificado (README, Convenciones): es el
 * aviso de Vite, que antes cubría todos los archivos.
 */
const INITIAL_CHUNK_LIMIT_KB = 500;
/**
 * three.js minificado pesa unos 740 kB y no se puede partir: es el motor del mapa 3D. Va en
 * su propio archivo, que solo se descarga al abrir la consola y queda en caché entre
 * versiones de la app. Por eso el aviso general sube a este valor y el límite del paquete
 * inicial lo vigila `initialChunkBudget`.
 */
const LAZY_CHUNK_WARNING_KB = 800;

/**
 * Falla la compilación si un archivo del paquete inicial (la entrada y lo que importa de
 * forma estática) pasa del límite. Las pantallas y el mapa 3D, que se cargan aparte, no
 * cuentan.
 */
function initialChunkBudget() {
  return {
    name: 'avonitor:initial-chunk-budget',
    generateBundle(_options, bundle) {
      const chunks = Object.values(bundle).filter((output) => output.type === 'chunk');
      const byFile = Object.fromEntries(chunks.map((chunk) => [chunk.fileName, chunk]));
      const initial = new Set();
      const visit = (fileName) => {
        if (initial.has(fileName) || !byFile[fileName]) return;
        initial.add(fileName);
        byFile[fileName].imports.forEach(visit);
      };
      chunks.filter((chunk) => chunk.isEntry).forEach((chunk) => visit(chunk.fileName));
      for (const fileName of initial) {
        const sizeKb = Buffer.byteLength(byFile[fileName].code) / 1000;
        if (sizeKb > INITIAL_CHUNK_LIMIT_KB) {
          this.error(
            `${fileName} es parte del paquete inicial y pesa ${Math.round(sizeKb)} kB; ` +
              `el límite es ${INITIAL_CHUNK_LIMIT_KB} kB.`,
          );
        }
      }
    },
  };
}

export default defineConfig({
  plugins: [react(), initialChunkBudget()],
  envDir: '../..',
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  build: {
    chunkSizeWarningLimit: LAZY_CHUNK_WARNING_KB,
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [{ name: 'three', test: /node_modules[\\/]three[\\/]/ }],
        },
      },
    },
  },
  test: {
    environment: 'jsdom',
    // Las pruebas prueban el cliente real; no deben cambiar según el .env de cada persona.
    env: { VITE_USE_MOCKS: 'false' },
  },
});
