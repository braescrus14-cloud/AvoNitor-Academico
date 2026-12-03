/**
 * Datos de ejemplo para los casos de uso que aún no tienen backend: análisis del modelo,
 * reportes, usuarios y monitoreo del sistema. La forma sigue docs/diseno/datos-api.md.
 * Los valores son ilustrativos; nada aquí es una regla del negocio.
 */
const MINUTE_MS = 60_000;
/** Cada cuánto el simulador "ejecuta" el modelo; solo para poblar el historial. */
const ANALYSIS_EVERY_MIN = 30;
const ANALYSIS_RUNS_PER_NODE = 8;
const MODEL_VERSION = 'irrigation-rf-0.1.0';

/**
 * Lecturas base de cada nodo para inventar entradas del modelo verosímiles. `light` es la
 * fracción de lecturas con luz de la hora (0–1), como la entrada `light_detected` real.
 */
const NODE_BASE = {
  'nodo-01': { soil: 35, temp: 24, humidity: 70, light: 0.9, online: true },
  'nodo-02': { soil: 29, temp: 20, humidity: 83, light: 0.7, online: false },
};

function wave(index, amplitude) {
  return Math.sin(index * 1.3) * amplitude;
}

function round(value) {
  return Math.round(value * 10) / 10;
}

/**
 * Entradas y resultado de una ejecución del modelo. El "resultado" sale de una regla
 * inventada solo para que el ejemplo sea coherente; el modelo real decide otra cosa.
 *
 * @param {{
 *   id: number,
 *   nodeId: string,
 *   createdAt: string,
 *   weather: { precipitation_mm: number, precipitation_probability_pct: number },
 *   index?: number,
 *   inputs?: object,
 *   trigger?: 'automatic' | 'manual',
 * }} params Con `inputs` (lecturas en vivo) se usan esas; si no, se inventan a partir de
 *   `index` para poblar el historial.
 */
export function buildAnalysisRun({
  id,
  nodeId,
  createdAt,
  index = 0,
  weather,
  inputs: sensorInputs,
  trigger = 'automatic',
}) {
  const base = NODE_BASE[nodeId];
  const inputs = {
    ...(sensorInputs ?? {
      soil_moisture_pct: round(base.soil + wave(index, 3)),
      air_temperature_c: round(base.temp + wave(index + 2, 2)),
      air_humidity_pct: round(base.humidity + wave(index + 4, 6)),
      light_detected: Math.round(Math.min(1, base.light + wave(index + 1, 0.1)) * 100) / 100,
    }),
    precipitation_mm: weather.precipitation_mm,
    precipitation_probability_pct: weather.precipitation_probability_pct,
  };
  const recommended = inputs.soil_moisture_pct < 40 && inputs.precipitation_mm < 5;
  return {
    id,
    node_id: nodeId,
    created_at: createdAt,
    irrigation_recommended: recommended,
    reason: recommended
      ? 'Humedad del suelo por debajo de lo habitual y poca lluvia en las últimas 24 h.'
      : 'Humedad del suelo suficiente o suficiente lluvia en las últimas 24 h.',
    model_version: MODEL_VERSION,
    trigger,
    inputs,
  };
}

/**
 * @param {Date} now
 * @param {{ precipitation_mm: number, precipitation_probability_pct: number }} weather
 */
export function createUseCaseSeeds(now, weather) {
  const ago = (minutes) => new Date(now.getTime() - minutes * MINUTE_MS).toISOString();

  const analysisRuns = Object.keys(NODE_BASE).flatMap((nodeId, nodeIndex) =>
    Array.from({ length: ANALYSIS_RUNS_PER_NODE }, (_, index) =>
      buildAnalysisRun({
        id: 500 - nodeIndex * 100 - index,
        nodeId,
        // El nodo desconectado dejó de analizarse cuando perdió la conexión.
        createdAt: ago((nodeIndex === 1 ? 150 : 12) + index * ANALYSIS_EVERY_MIN),
        index: index + 1,
        weather,
      }),
    ),
  );

  return {
    analysisRuns,
    model: {
      model_version: MODEL_VERSION,
      algorithm: 'Random Forest',
      trained_at: ago(9 * 24 * 60),
      features: [
        'soil_moisture_pct',
        'air_temperature_c',
        'air_humidity_pct',
        'light_detected',
        'precipitation_mm',
        'precipitation_probability_pct',
      ],
      // Métricas y metas de ejemplo hasta que ml/ publique las del modelo entrenado.
      metrics: { accuracy: 0.87, f1: 0.84 },
      targets: { accuracy: 0.8, f1: 0.8 },
      schedule_minutes: ANALYSIS_EVERY_MIN,
    },
    reports: [
      {
        id: 'r-0012',
        title: 'Semana 41 · Finca UTS',
        from: ago(7 * 24 * 60),
        to: ago(10),
        node_ids: ['nodo-01', 'nodo-02'],
        created_at: ago(5),
        created_by: 'Ana Pérez',
        status: 'ready',
      },
    ],
    // Dominio reservado .example (RFC 2606): ningún correo del simulador es de una persona real.
    users: [
      {
        id: 1,
        name: 'Ana Pérez',
        email: 'agricultor@avonitor.example',
        role: 'farmer',
        farm_ids: ['finca-uts'],
        status: 'active',
        last_login_at: ago(5),
      },
      {
        id: 2,
        name: 'Carlos Ruiz',
        email: 'admin@avonitor.example',
        role: 'admin',
        farm_ids: [],
        status: 'active',
        last_login_at: ago(26 * 60),
      },
      {
        id: 3,
        name: 'Luis Gómez',
        email: 'luis.gomez@avonitor.example',
        role: 'farmer',
        farm_ids: ['finca-uts'],
        status: 'invited',
        last_login_at: null,
      },
    ],
    weatherService: {
      provider: 'Open-Meteo',
      status: 'ok',
      last_success_at: ago(150),
      success_rate_24h_pct: 96,
      checks: Array.from({ length: 6 }, (_, index) => ({
        at: ago(150 + index * 180),
        status: index === 3 ? 'error' : 'ok',
        latency_ms: index === 3 ? null : 180 + index * 35,
        detail: index === 3 ? 'Tiempo de espera agotado' : null,
      })),
    },
  };
}
