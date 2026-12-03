/**
 * Textos de la página de presentación. Solo cuentan lo que el sistema hace hoy (README del
 * repositorio, docs/diseno/README.md y ADR 0005 y 0006); lo que aún no existe va en
 * `ROADMAP`, dicho como futuro. Las cifras de `FACTS` salen de las constantes del código.
 */
import alertsPage from '@/assets/landing/pages/alerts.webp';
import analysisPage from '@/assets/landing/pages/analysis.webp';
import consolePage from '@/assets/landing/pages/console.webp';
import historyPage from '@/assets/landing/pages/history.webp';
import irrigationPage from '@/assets/landing/pages/irrigation.webp';
import nodesPage from '@/assets/landing/pages/nodes.webp';
import reportsPage from '@/assets/landing/pages/reports.webp';
import { LIVE_REFRESH_MS } from '@/lib/live';
import { TIMELINE_RANGES } from '@/lib/timeline';
import { HISTORY_VARIABLES } from '@/lib/variables';

/** Lo que hace la plataforma, en tres palabras, bajo los botones de la portada. */
export const HERO_HIGHLIGHTS = [
  { icon: 'activity', label: 'Monitoreo en tiempo real' },
  { icon: 'brain', label: 'Predicción con IA' },
  { icon: 'drop', label: 'Riego automático' },
];

/**
 * Las cuatro tarjetas bajo la portada. `tone` elige el color del ícono (`--var-*` de los
 * tokens): cada módulo con el suyo, para no pintar todo de verde.
 */
export const HERO_FEATURES = [
  {
    icon: 'leaf',
    tone: 'soil',
    title: 'Monitoreo del cultivo',
    text: 'Humedad del suelo, temperatura, humedad del aire y luz de cada lote, en vivo.',
  },
  {
    icon: 'brain',
    tone: 'ph',
    title: 'Inteligencia artificial',
    text: 'Un modelo recomienda cuándo regar y avisa si una lectura no tiene sentido.',
  },
  {
    icon: 'cloud',
    tone: 'humidity',
    title: 'Datos climáticos',
    text: 'La lluvia y el pronóstico de la finca entran en cada recomendación.',
  },
  {
    icon: 'valve',
    tone: 'light',
    title: 'Riego automático',
    text: 'La válvula se abre cuando hace falta y siempre se cierra sola a tiempo.',
  },
];

/**
 * Capítulos del video de la portada (`assets/landing/avonitor-demo.mp4`), en segundos. Salen
 * de la composición de docs/marca/video-landing (la portada y el cierre no llevan botón): si
 * se vuelve a renderizar, se actualizan.
 */
export const VIDEO_CHAPTERS = [
  { start: 3, title: 'La finca en 3D' },
  { start: 13.04, title: 'Repasar el día' },
  { start: 22.22, title: 'Nodos y su kit' },
  { start: 32.28, title: 'Alertas' },
  { start: 41.23, title: 'Análisis del modelo' },
  { start: 52.9, title: 'Riego seguro' },
  { start: 61.55, title: 'Histórico' },
  { start: 71.5, title: 'Reportes' },
];

/**
 * El recorrido de un dato, del nodo en el campo a la válvula. `signal` es lo que muestra la
 * estación del diagrama cuando el paso está activo: textos de la propia app.
 */
export const STEPS = [
  {
    icon: 'chip',
    title: 'Mide',
    text: 'Cada nodo ESP32 mide la humedad del suelo, la temperatura y la humedad del aire y la luz, y lo envía al servidor.',
    signal: 'Nueva lectura del suelo y el aire',
  },
  {
    icon: 'brain',
    title: 'Analiza',
    text: 'Un modelo de inteligencia artificial cruza las lecturas con el pronóstico del clima y recomienda si conviene regar.',
    signal: 'Riego recomendado',
  },
  {
    icon: 'drop',
    title: 'Riega',
    text: 'La válvula se abre sola cuando el modelo lo recomienda, o desde la aplicación, siempre con un tiempo máximo.',
    signal: 'Regando · se apaga sola',
  },
  {
    icon: 'bell',
    title: 'Avisa',
    text: 'Si un nodo se desconecta o el suelo se seca, llega una alerta que dice qué revisar.',
    signal: 'Nodo 02 desconectado',
  },
];

/** Para qué sirve cada variable, por la clave de `lib/variables.js`. */
export const VARIABLE_NOTES = {
  soil_moisture_pct: 'Cuánta agua tiene la raíz. Un nodo puede llevar dos sensores.',
  air_temperature_c: 'El calor del día y el frío de la madrugada en el lote.',
  air_humidity_pct: 'Qué tan seco está el aire y cuánto transpira el árbol.',
  light_detected: 'Si al lote le llega luz o está oscuro; el sensor no mide cuánta.',
  soil_ph: 'Lo anota usted con su medidor; queda en el histórico junto a lo demás.',
};

/**
 * Páginas de trabajo de la plataforma. `preview` elige la muestra en vivo, `image` es una
 * captura real de la página con la finca simulada y `highlights`, lo que se hace en ella.
 */
export const PLATFORM_FEATURES = [
  {
    preview: 'console',
    icon: 'mountain',
    title: 'Consola de la finca',
    text: 'Lo primero que ve al entrar: el mapa 3D, el estado de la finca, la línea de tiempo y las gráficas del día en una sola pantalla.',
    image: consolePage,
    highlights: [
      'Mapa 3D con la humedad del suelo de cada lote',
      'Estado de un vistazo: atención, riego y conexión',
      'Línea de tiempo de 24 h o 7 días para repasar como un video',
    ],
  },
  {
    preview: 'nodes',
    icon: 'chip',
    title: 'Nodos y su kit',
    text: 'Cada nodo con su kit en vivo: si está conectado, qué miden sus sensores y si está regando.',
    image: nodesPage,
    highlights: [
      'La ficha del nodo, pieza por pieza: suelo, aire, luz y válvula',
      'Señal Wi-Fi, último dato y alertas activas',
      'Comparación de los nodos y registro del pH',
    ],
  },
  {
    preview: 'irrigation',
    icon: 'valve',
    title: 'Riego manual y automático',
    text: 'Abra la válvula con un tiempo seguro o deje que decida el modelo, y vea el agua de la bomba.',
    image: irrigationPage,
    highlights: [
      'Riego manual con tiempo máximo y confirmación',
      'Modo automático con cuenta regresiva: la válvula se cierra sola',
      'Bomba y tanque: litros por día y agua disponible',
    ],
  },
  {
    preview: 'alerts',
    icon: 'bell',
    title: 'Alertas en vivo',
    text: 'Reglas que vigilan la finca y una bandeja de lo más grave a lo informativo; llegan solas, sin recargar.',
    image: alertsPage,
    highlights: [
      'Reglas con umbral que se pueden ajustar',
      'Cada aviso explica qué pasó y qué revisar',
      'Marcar como vista o resolver',
    ],
  },
  {
    preview: 'analysis',
    icon: 'sparkles',
    title: 'Análisis del modelo',
    text: 'Qué recomienda para cada nodo y con qué datos lo decidió.',
    image: analysisPage,
    highlights: [
      'El recorrido: sensores, clima, modelo y resultado',
      'Historial de análisis con el porqué de cada uno',
      'Analizar ahora o esperar el análisis automático',
    ],
  },
  {
    preview: 'history',
    icon: 'chart',
    title: 'Histórico',
    text: 'Cualquier variable, en vivo o en el periodo que elija, y hasta tres nodos en la misma gráfica.',
    image: historyPage,
    highlights: [
      'En vivo, 24 h, 7 o 30 días, o las fechas que elija',
      'Comparación de nodos con promedio, mínimo y máximo',
      'Los datos se descargan en CSV',
    ],
  },
  {
    preview: 'reports',
    icon: 'report',
    title: 'Reportes',
    text: 'Un resumen por periodo de variables, riegos, agua, análisis y alertas, listo para imprimir.',
    image: reportsPage,
    highlights: [
      'Riegos, agua, análisis y alertas del periodo',
      'Cada variable comparada entre los nodos',
      'Imprimir, guardar en PDF o descargar en CSV',
    ],
  },
];

/**
 * Salvaguardas del riego (AGENTS.md, «Seguridad»): no dependen de la aplicación. `scenario`
 * es la escena 3D que la demuestra (`safetyTimeline.js`).
 */
export const SAFEGUARDS = [
  {
    scenario: 'boot',
    icon: 'shield',
    title: 'Arranca cerrada',
    text: 'La válvula arranca cerrada cada vez que el nodo se enciende.',
  },
  {
    scenario: 'timer',
    icon: 'timer',
    title: 'Tiempo máximo',
    text: 'Toda orden lleva un tiempo máximo: al cumplirlo, se cierra sola.',
  },
  {
    scenario: 'offline',
    icon: 'wifiOff',
    title: 'Sin conexión, sin riego',
    text: 'Si el nodo pierde la conexión, corta el riego.',
  },
];

/** Cifras de la franja bajo la portada. */
export const FACTS = [
  {
    value: `${LIVE_REFRESH_MS / 1000} s`,
    label: 'entre una actualización y la siguiente',
  },
  {
    value: String(HISTORY_VARIABLES.length),
    label: 'variables del cultivo, cada una con su unidad',
  },
  {
    value: TIMELINE_RANGES.map((range) => range.label).join(' · '),
    label: 'de historia para repasar como un video',
  },
  { value: String(SAFEGUARDS.length), label: 'protecciones del riego que viven en el nodo' },
];

/** Lo que viene después del riego, según el alcance del proyecto. */
export const ROADMAP = [
  { icon: 'scanEye', label: 'Plagas' },
  { icon: 'activity', label: 'Bacterias' },
  { icon: 'leaf', label: 'Enfermedades' },
];

/** Anclas a las secciones de la página (barra superior y pie). */
export const SECTION_LINKS = [
  { href: '#consola', label: 'La consola' },
  { href: '#como-funciona', label: 'Cómo funciona' },
  { href: '#que-mide', label: 'Qué mide' },
  { href: '#plataforma', label: 'Páginas' },
  { href: '#riego-seguro', label: 'Riego seguro' },
];
