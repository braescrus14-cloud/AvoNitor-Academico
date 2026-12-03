/**
 * Convierte los cuadros de `record.mjs` en un clip MP4 a 30 fps por capítulo. Cada cuadro
 * dura hasta que llega el siguiente (Chrome solo envía cuadros cuando la pantalla cambia),
 * así el clip conserva el ritmo real de la grabación. Después `CLIP_EDITS` deja solo los
 * tramos útiles de cada capítulo, acelerados.
 *
 * Uso: node build-clips.mjs <carpeta-de-la-grabación> <carpeta-de-clips>
 */
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const RECORDING_DIR = path.resolve(process.argv[2] ?? 'recording');
const CLIPS_DIR = path.resolve(process.argv[3] ?? 'composition/clips');
const FPS = 30;
/** Calidad casi sin pérdida: el render final de HyperFrames comprime de nuevo. */
const CRF = 14;

/**
 * Tramos que se conservan de cada capítulo, en segundos del capítulo grabado, y a qué
 * velocidad se reproduce cada uno (1 = tiempo real). Se eligieron viendo la grabación: quitan
 * las esperas de carga y los movimientos lentos del ratón para que el video dure cerca de un
 * minuto y medio. Si se vuelve a grabar, hay que revisarlos.
 */
const CLIP_EDITS = {
  finca: [
    { from: 0.5, to: 6.5, speed: 1.5 },
    { from: 15.5, to: 25.8, speed: 1.6 },
  ],
  'linea-de-tiempo': [{ from: 2.5, to: 25.5, speed: 2.4 }],
  nodos: [
    { from: 4.2, to: 10.5, speed: 1.6 },
    { from: 10.5, to: 22.9, speed: 1.9 },
  ],
  alertas: [{ from: 3.4, to: 19.3, speed: 1.7 }],
  analisis: [
    { from: 8.8, to: 15, speed: 1.6 },
    { from: 16.5, to: 32.9, speed: 2 },
  ],
  riego: [{ from: 3.8, to: 21, speed: 1.9 }],
  historico: [
    { from: 4.8, to: 19.5, speed: 2 },
    { from: 22.5, to: 27, speed: 1.5 },
  ],
  reportes: [{ from: 4.6, to: 17.7, speed: 1.6 }],
};

/** Corta y acelera los tramos de un clip en tiempo real y los une en uno solo. */
function editClip(rawFile, output, segments) {
  const parts = segments.map(
    (segment, index) =>
      `[0:v]trim=start=${segment.from}:end=${segment.to},` +
      `setpts=(PTS-STARTPTS)/${segment.speed},fps=${FPS}[s${index}]`,
  );
  const inputs = segments.map((_, index) => `[s${index}]`).join('');
  const graph = `${parts.join(';')};${inputs}concat=n=${segments.length}:v=1:a=0,format=yuv420p[out]`;
  execFileSync('ffmpeg', [
    '-y', '-loglevel', 'error', '-i', rawFile,
    '-filter_complex', graph, '-map', '[out]',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', String(CRF), '-movflags', '+faststart',
    output,
  ]);
  return segments.reduce((total, segment) => total + (segment.to - segment.from) / segment.speed, 0);
}

const { frames, chapters } = JSON.parse(
  fs.readFileSync(path.join(RECORDING_DIR, 'chapters.json'), 'utf8'),
);
fs.mkdirSync(CLIPS_DIR, { recursive: true });

const summary = [];
for (const chapter of chapters) {
  const start = chapter.start;
  // El último cuadro anterior al inicio abre el clip, para no empezar en negro.
  const firstIndex = Math.max(0, frames.findLastIndex((frame) => frame.t <= start));
  const chapterFrames = frames.slice(firstIndex).filter((frame) => frame.t < chapter.end);
  const lines = chapterFrames.map((frame, index) => {
    const from = Math.max(frame.t, start);
    const next = chapterFrames[index + 1]?.t ?? chapter.end;
    const duration = Math.max(next - from, 1 / FPS / 4);
    const file = path.join(RECORDING_DIR, 'frames', frame.file).replaceAll('\\', '/');
    return `file '${file}'\nduration ${duration.toFixed(4)}`;
  });
  // El formato concat ignora la duración del último archivo si no se repite.
  lines.push(lines.at(-1).split('\n')[0]);
  const listFile = path.join(CLIPS_DIR, `${chapter.id}.txt`);
  fs.writeFileSync(listFile, lines.join('\n'));
  const rawFile = path.join(CLIPS_DIR, `${chapter.id}.raw.mp4`);
  execFileSync('ffmpeg', [
    '-y', '-loglevel', 'error',
    '-f', 'concat', '-safe', '0', '-i', listFile,
    '-vf', `fps=${FPS},format=yuv420p`,
    '-c:v', 'libx264', '-preset', 'slow', '-crf', String(CRF),
    rawFile,
  ]);
  fs.rmSync(listFile);
  const segments = CLIP_EDITS[chapter.id] ?? [{ from: 0, to: chapter.end - start, speed: 1 }];
  const durationS = editClip(rawFile, path.join(CLIPS_DIR, `${chapter.id}.mp4`), segments);
  summary.push({ id: chapter.id, title: chapter.title, durationS: Number(durationS.toFixed(2)) });
}
fs.writeFileSync(path.join(CLIPS_DIR, 'clips.json'), JSON.stringify(summary, null, 2));
console.table(summary);
