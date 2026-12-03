import { useMemo } from 'react';
import { Color } from 'three';

import { CameraRig } from './CameraRig';
import { Dust } from './Dust';
import { FarmStructures } from './FarmStructures';
import { IrrigationNetwork } from './IrrigationNetwork';
import { moistureAt } from './moisture';
import { LabelDeclutter } from './LabelDeclutter';
import { NodeMarker } from './NodeMarker';
import { Rain } from './Rain';
import { SoilCracks } from './SoilCracks';
import { lightAt } from './sky';
import { Terrain } from './Terrain';
import { TreeInstances } from './TreeInstances';
import { drynessLevel, rainLevel } from './weather';

/** La neblina empieza después de la finca y tapa el borde del terreno en el horizonte. */
const FOG_NEAR_M = 260;
const FOG_FAR_M = 820;
/** La luz se recalcula cada 5 min del reloj de la escena: suficiente para el sol. */
const LIGHT_STEP_MS = 5 * 60_000;
/** Con el aguacero completo: cielo encapotado, menos sol y la neblina más cerca. */
const STORM_SKY = 0.75;
const STORM_SUN_CUT = 0.65;
const STORM_FOG_CUT = 0.5;

/** Humedad de cada nodo a partir de su clave estable (`37.9|-|41.0`; `-` es sin dato). */
const parseSoils = (key) => key.split('|').map((value) => (value === '-' ? null : Number(value)));

/** Cielo, sol y neblina según la hora que muestra la consola y la lluvia (`rain`, 0–1). */
function Lighting({ at, rain, palette, shadows }) {
  const step = Math.floor(at / LIGHT_STEP_MS);
  const light = useMemo(() => lightAt(step * LIGHT_STEP_MS), [step]);
  const sky = useMemo(
    () =>
      new Color(0, 0, 0)
        .add(palette.skyDay.clone().multiplyScalar(light.sky.day))
        .add(palette.skyDusk.clone().multiplyScalar(light.sky.dusk))
        .add(palette.skyNight.clone().multiplyScalar(light.sky.night))
        .lerp(palette.skyStorm.clone().multiplyScalar(1 - light.sky.night), rain * STORM_SKY),
    [light, rain, palette],
  );
  // De noche la luz ambiental es de luna, no del cielo casi negro, o el terreno no se lee.
  const ambient = useMemo(
    () => sky.clone().lerp(palette.moonlight, light.sky.night),
    [sky, light, palette],
  );
  const fog = 1 - rain * STORM_FOG_CUT;
  return (
    <>
      <color attach="background" args={[sky]} />
      <fog attach="fog" args={[sky, FOG_NEAR_M * fog, FOG_FAR_M * fog]} />
      <hemisphereLight args={[ambient, palette.earth, light.ambientIntensity]} />
      <directionalLight
        position={light.moonPosition}
        color={palette.moonlight}
        intensity={light.moonIntensity * (1 - rain * STORM_SUN_CUT)}
      />
      <directionalLight
        position={light.sunPosition}
        intensity={light.sunIntensity * (1 - rain * STORM_SUN_CUT)}
        castShadow={shadows}
        shadow-mapSize={[2048, 2048]}
        shadow-camera-left={-150}
        shadow-camera-right={150}
        shadow-camera-top={150}
        shadow-camera-bottom={-150}
        shadow-camera-far={900}
        shadow-bias={-0.0004}
      />
    </>
  );
}

/**
 * Aguacates del croquis. Con `soilKey` (la capa de clima encendida), cada copa palidece según
 * lo seco que miden los nodos el suelo bajo ella.
 */
function Orchard({ layout, soilKey, palette, shadows }) {
  const canopy = useMemo(() => [palette.canopy, palette.canopyLight], [palette]);
  const dryTint = useMemo(() => {
    if (soilKey === null) return undefined;
    const soils = parseSoils(soilKey);
    const sources = layout.nodes.map((node, index) => ({
      x: node.x,
      z: node.z,
      soil: soils[index],
    }));
    return {
      color: palette.canopyDry,
      levels: layout.trees.map((tree) => drynessLevel(moistureAt(tree.x, tree.z, sources))),
    };
  }, [soilKey, layout, palette]);
  return (
    <TreeInstances
      items={layout.trees}
      shape="round"
      colors={canopy}
      trunkColor={palette.trunk}
      castShadow={shadows}
      dryTint={dryTint}
    />
  );
}

/**
 * Contenido 3D de la finca (va dentro del `<Canvas>` de FarmStage): luz según la hora,
 * relieve con la capa de humedad, árboles, red de riego, construcciones y nodos. La capa de
 * clima agrega la lluvia de esa hora (cielo, gotas, suelo mojado) y el suelo seco que miden
 * los nodos (grietas, polvo, copas pálidas).
 *
 * @param {{
 *   layout: ReturnType<typeof import('@/lib/farmLayout').buildFarmLayout>,
 *   snapshots: ReturnType<typeof import('@/lib/timeline').nodeSnapshots>,
 *   alertCounts: Record<string, number>,
 *   at: number,
 *   rainMm: number | null,
 *   layers: Record<string, { on: boolean, opacity: number }>,
 *   selectedNodeId: string | null,
 *   onSelect: (nodeId: string) => void,
 *   camera: object,
 *   palette: Record<string, Color>,
 *   shadows: boolean,
 *   reduceMotion: boolean,
 * }} props `camera` agrupa lo que necesita CameraRig.
 */
export function FarmScene({
  layout,
  snapshots,
  alertCounts,
  at,
  rainMm,
  layers,
  selectedNodeId,
  onSelect,
  camera,
  palette,
  shadows,
  reduceMotion,
}) {
  const byId = Object.fromEntries(snapshots.map((snapshot) => [snapshot.node_id, snapshot]));
  const forest = useMemo(() => [palette.forest, palette.canopy], [palette]);
  // Clave estable de la humedad: se recalcula cuando cambia una décima, no en cada cuadro.
  const soilKey = layout.nodes
    .map((node) => byId[node.node_id]?.soil)
    .map((soil) => (typeof soil === 'number' ? soil.toFixed(1) : '-'))
    .join('|');
  const soils = parseSoils(soilKey);
  const weatherOn = layers.weather.on;
  const rain = weatherOn ? rainLevel(rainMm) : 0;
  // Suelo seco que miden los nodos; mientras llueve no hay polvo, pero las grietas siguen.
  const drySources = weatherOn
    ? layout.nodes.map((node, index) => ({
        x: node.x,
        z: node.z,
        dryness: drynessLevel(soils[index]),
      }))
    : [];

  return (
    <>
      <Lighting at={at} rain={rain} palette={palette} shadows={shadows} />
      <Terrain
        layout={layout}
        soils={soils}
        moisture={layers.moisture}
        weather={{ on: weatherOn, rain }}
        palette={palette}
      />
      {rain > 0 && (
        <Rain
          level={rain}
          bounds={layout.bounds}
          color={palette.rain}
          reduceMotion={reduceMotion}
        />
      )}
      <SoilCracks sources={drySources} color={palette.soilCracked} />
      <Dust sources={rain ? [] : drySources} color={palette.dust} reduceMotion={reduceMotion} />
      {layers.orchard.on && (
        <Orchard
          layout={layout}
          soilKey={weatherOn ? soilKey : null}
          palette={palette}
          shadows={shadows}
        />
      )}
      {layers.forest.on && (
        <TreeInstances
          items={layout.forest}
          shape="cone"
          colors={forest}
          trunkColor={palette.trunk}
        />
      )}
      <IrrigationNetwork
        layout={layout}
        irrigatingIds={snapshots.filter((item) => item.irrigating).map((item) => item.node_id)}
        layer={layers.irrigation}
        palette={palette}
        reduceMotion={reduceMotion}
      />
      <FarmStructures
        layout={layout}
        showLots={layers.lots.on}
        showLabels={layers.labels.on}
        palette={palette}
      />
      {layout.nodes.map((node) => (
        <NodeMarker
          key={node.node_id}
          node={node}
          snapshot={byId[node.node_id]}
          selected={node.node_id === selectedNodeId}
          alertCount={alertCounts[node.node_id] ?? 0}
          showLabel={layers.labels.on}
          signal={layers.signal}
          palette={palette}
          onSelect={onSelect}
          reduceMotion={reduceMotion}
        />
      ))}
      {layers.labels.on && <LabelDeclutter />}
      <CameraRig layout={layout} reduceMotion={reduceMotion} {...camera} />
    </>
  );
}
