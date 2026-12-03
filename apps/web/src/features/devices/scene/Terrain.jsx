import { useEffect, useLayoutEffect, useMemo } from 'react';
import { BufferAttribute, Color, PlaneGeometry } from 'three';

import { TERRAIN_SIZE_M, terrainHeight } from '@/lib/farmLayout';
import { fbm } from '@/lib/noise';

import { insideFarm, moistureAt, moistureLevel } from './moisture';
import { drynessLevel } from './weather';

/** Celdas por lado: 5 m por celda, el estilo facetado de un croquis. */
const SEGMENTS = 180;
/** Altura desde la que el terreno pasa de pasto a tierra y luego a roca. */
const EARTH_FROM_M = 18;
const ROCK_FROM_M = 70;
/** Las grietas son las crestas de un ruido de ~7 m: así salen líneas quebradas, no manchas. */
const CRACK_SCALE_M = 7;
const CRACK_RIDGE = 0.8;
/** Con el aguacero completo el suelo se oscurece así y brilla un poco (menos rugoso). */
const WET_DARKEN = 0.3;
const DRY_ROUGHNESS = 0.95;
const WET_ROUGHNESS = 0.55;

const mixed = new Color();

/** Color natural de cada vértice según altura, pendiente y un poco de ruido. */
function baseColors(geometry, palette) {
  const positions = geometry.attributes.position;
  const normals = geometry.attributes.normal;
  const colors = new Float32Array(positions.count * 3);
  for (let index = 0; index < positions.count; index += 1) {
    const x = positions.getX(index);
    const y = positions.getY(index);
    const z = positions.getZ(index);
    const steep = 1 - normals.getY(index);
    const patch = fbm(x / 35, z / 35, 3);
    mixed
      .copy(palette.grass)
      .lerp(
        palette.earth,
        Math.min(1, Math.max(0, (y - EARTH_FROM_M) / 40) + steep * 1.6 + (patch - 0.5) * 0.5),
      );
    mixed.lerp(palette.rock, Math.min(1, Math.max(0, (y - ROCK_FROM_M) / 60)));
    mixed.toArray(colors, index * 3);
  }
  return colors;
}

/**
 * Relieve de la finca y sus alrededores, con la capa de humedad del suelo pintada encima
 * dentro de la finca (de seco a húmedo según MOISTURE_SCALE_PCT). Con la capa de clima, el
 * suelo seco se agrieta (según `drynessLevel`) y la lluvia lo oscurece y le da brillo.
 *
 * @param {{
 *   layout: ReturnType<typeof import('@/lib/farmLayout').buildFarmLayout>,
 *   soils: (number | null)[],
 *   moisture: { on: boolean, opacity: number },
 *   weather: { on: boolean, rain: number },
 *   palette: Record<string, Color>,
 * }} props `soils`: humedad de cada nodo de `layout.nodes` en el instante mostrado; `rain`,
 *   cuánto se ve la lluvia (0–1, `rainLevel`).
 */
export function Terrain({ layout, soils, moisture, weather, palette }) {
  const geometry = useMemo(() => {
    const plane = new PlaneGeometry(TERRAIN_SIZE_M, TERRAIN_SIZE_M, SEGMENTS, SEGMENTS);
    plane.rotateX(-Math.PI / 2);
    const positions = plane.attributes.position;
    for (let index = 0; index < positions.count; index += 1) {
      positions.setY(index, terrainHeight(positions.getX(index), positions.getZ(index)));
    }
    plane.computeVertexNormals();
    return plane;
  }, []);
  const base = useMemo(() => baseColors(geometry, palette), [geometry, palette]);

  // Clave estable de la humedad: se repinta cuando cambia una décima, no en cada render.
  const soilKey = soils.map((soil) => (typeof soil === 'number' ? soil.toFixed(1) : '-')).join('|');

  useLayoutEffect(() => {
    const colors = new Float32Array(base);
    const values = soilKey.split('|');
    const sources = layout.nodes.map((node, index) => ({
      x: node.x,
      z: node.z,
      soil: values[index] === '-' ? null : Number(values[index]),
    }));
    const positions = geometry.attributes.position;
    const wet = new Color();
    const rain = weather.on ? weather.rain : 0;
    for (let index = 0; index < positions.count; index += 1) {
      const x = positions.getX(index);
      const z = positions.getZ(index);
      mixed.fromArray(colors, index * 3);
      const inside = insideFarm(x, z, layout.bounds);
      const soil = inside && (moisture.on || weather.on) ? moistureAt(x, z, sources) : null;
      if (soil !== null && moisture.on) {
        wet.copy(palette.soilDry).lerp(palette.soilWet, moistureLevel(soil));
        mixed.lerp(wet, inside * moisture.opacity * 0.85);
      }
      if (soil !== null && weather.on) {
        const ridge = 1 - Math.abs(2 * fbm(x / CRACK_SCALE_M + 11, z / CRACK_SCALE_M + 5, 2) - 1);
        if (ridge > CRACK_RIDGE) mixed.lerp(palette.soilCracked, inside * drynessLevel(soil) * 0.9);
      }
      mixed.multiplyScalar(1 - rain * WET_DARKEN);
      mixed.toArray(colors, index * 3);
    }
    geometry.setAttribute('color', new BufferAttribute(colors, 3));
  }, [
    geometry,
    base,
    soilKey,
    moisture.on,
    moisture.opacity,
    weather.on,
    weather.rain,
    layout,
    palette,
  ]);

  useEffect(() => () => geometry.dispose(), [geometry]);

  return (
    <mesh geometry={geometry} receiveShadow>
      <meshStandardMaterial
        vertexColors
        flatShading
        roughness={
          DRY_ROUGHNESS + (WET_ROUGHNESS - DRY_ROUGHNESS) * (weather.on ? weather.rain : 0)
        }
        metalness={0}
      />
    </mesh>
  );
}
