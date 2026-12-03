/**
 * Gráficas de la consola armadas con lo que devuelve useFarmTimeline: solo eligen qué serie
 * va en cada gráfica, con qué nombre y color. Los valores son los de la API.
 */
import { formatNumber } from '@/lib/format';
import { cumulativeWaterSeries, irrigationAt } from '@/lib/timeline';

/**
 * Un color por nodo (--series-node-1 … --series-node-5); se repiten desde el sexto. Con dos
 * colores, el tercer nodo se pintaba igual que el primero y la comparación no se leía.
 */
export const NODE_TONES = ['node-1', 'node-2', 'node-3', 'node-4', 'node-5'];
/** Puntos de las curvas calculadas: 96 en la ventana (cada 15 min en 24 h). */
const COMPUTED_POINTS = 96;

/**
 * Una serie por nodo. Con un solo nodo no hay nada que comparar y la línea toma el color de la
 * variable (`ownTone`), el mismo de sus tarjetas.
 */
const perNode = (nodes, series, variable, ownTone) =>
  nodes.map((node, index) => ({
    key: node.node_id,
    label: node.name,
    tone: nodes.length === 1 ? ownTone : NODE_TONES[index % NODE_TONES.length],
    points: series[node.node_id]?.[variable] ?? [],
  }));

/**
 * Resumen en texto de las variables continuas: «mín 20 · prom 45 · máx 87 %». Con
 * `summary: 'range'` las gráficas grandes lo muestran como tres cifras separadas.
 */
const rangeText = (decimals, unit) => (summary) =>
  `mín ${formatNumber(summary.min, decimals)} · prom ${formatNumber(summary.avg, decimals)} · máx ${formatNumber(summary.max, decimals)} ${unit}`;

/**
 * @param {{ nodes: object[], series: Record<string, Record<string, object[]>> }} timeline
 * @param {object[]} [only] Nodos a mostrar; por defecto todos.
 */
export const soilChart = ({ nodes, series }, only = nodes) => ({
  key: 'soil',
  title: 'Humedad del suelo',
  unit: '%',
  decimals: 1,
  hint: 'Cuánta agua tiene el suelo junto a cada nodo. Más arriba, más húmedo; si baja mucho, toca regar.',
  describe: rangeText(1, '%'),
  summary: 'range',
  series: perNode(only, series, 'soil_moisture_pct', 'soil'),
});

/**
 * @param {{ nodes: object[], series: Record<string, Record<string, object[]>> }} timeline
 * @param {object[]} [only]
 */
export const temperatureChart = ({ nodes, series }, only = nodes) => ({
  key: 'temp',
  title: 'Temperatura del aire',
  unit: '°C',
  decimals: 1,
  hint: 'Temperatura junto a cada nodo. Con calor el suelo se seca más rápido.',
  describe: rangeText(1, '°C'),
  summary: 'range',
  series: perNode(only, series, 'air_temperature_c', 'temp'),
});

/**
 * @param {{ nodes: object[], series: Record<string, Record<string, object[]>> }} timeline
 * @param {object[]} [only]
 */
export const humidityChart = ({ nodes, series }, only = nodes) => ({
  key: 'humidity',
  title: 'Humedad del aire',
  unit: '%',
  decimals: 0,
  hint: 'Humedad relativa del aire. Aire seco hace que la planta pierda más agua.',
  describe: rangeText(0, '%'),
  summary: 'range',
  series: perNode(only, series, 'air_humidity_pct', 'humidity'),
});

/**
 * Agua aplicada desde el inicio de la ventana, sumando las órdenes que reciba: toda la finca,
 * o un nodo si se le pasan solo las suyas (entonces `label` es el nombre del nodo).
 *
 * @param {{ commands?: object[], from: number, to: number }} timeline
 * @param {string} [label]
 */
export const waterChart = ({ commands, from, to }, label = 'Finca') => ({
  key: 'water',
  title: 'Agua aplicada',
  unit: 'L',
  decimals: 0,
  floor: [0, 0],
  hint: 'Litros entregados desde el inicio de la ventana. Cada escalón es un riego.',
  describe: (summary) => `${formatNumber(summary.last, 0)} L en la ventana`,
  series: [
    {
      key: 'water',
      label,
      tone: 'water',
      points: cumulativeWaterSeries(commands, from, to, (to - from) / COMPUTED_POINTS),
    },
  ],
});

/**
 * Válvula de cada nodo en escalones: 1 abierta, 0 cerrada, según el registro de órdenes.
 *
 * @param {{ nodes: object[], commands?: object[], from: number, to: number }} timeline
 * @param {object[]} [only]
 */
export function valveChart({ nodes, commands, from, to }, only = nodes) {
  const stepMs = (to - from) / COMPUTED_POINTS;
  return {
    key: 'valve',
    title: 'Válvula',
    unit: 'abierta o cerrada',
    decimals: 0,
    floor: [0, 1],
    step: true,
    states: ['Cerrada', 'Abierta'],
    hint: 'Arriba, la válvula estaba abierta y el nodo regaba; abajo, cerrada.',
    describe: (summary) => `Abierta ${formatNumber(summary.avg * 100, 0)} % del tiempo`,
    series: only.map((node) => {
      const points = [];
      for (let at = from; at <= to; at += stepMs) {
        const open = irrigationAt(commands, node.node_id, at) ? 1 : 0;
        points.push({ ts: new Date(at).toISOString(), avg: open });
      }
      return {
        key: node.node_id,
        label: node.name,
        tone: NODE_TONES[nodes.indexOf(node) % NODE_TONES.length],
        points,
      };
    }),
  };
}

/**
 * Lo que recomendó el modelo en cada ejecución, en escalones: 1 regar, 0 no regar.
 *
 * @param {{ nodes: object[], runs?: object[] }} timeline
 * @param {object[]} [only]
 */
export const recommendationChart = ({ nodes, runs = [] }, only = nodes) => ({
  key: 'recommendation',
  title: 'Riego recomendado',
  unit: 'regar o no',
  decimals: 0,
  floor: [0, 1],
  step: true,
  states: ['No regar', 'Regar'],
  hint: 'Lo que dijo el modelo en cada análisis: arriba recomendó regar, abajo no.',
  describe: (summary) =>
    `Regar en ${Math.round(summary.avg * summary.count)} de ${summary.count} análisis`,
  series: only.map((node) => ({
    key: node.node_id,
    label: node.name,
    tone: NODE_TONES[nodes.indexOf(node) % NODE_TONES.length],
    points: runs
      .filter((run) => run.node_id === node.node_id)
      .map((run) => ({ ts: run.created_at, avg: run.irrigation_recommended ? 1 : 0 }))
      .sort((a, b) => Date.parse(a.ts) - Date.parse(b.ts)),
  })),
});
