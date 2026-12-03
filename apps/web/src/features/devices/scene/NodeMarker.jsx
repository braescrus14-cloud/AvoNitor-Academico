import { useFrame } from '@react-three/fiber';
import { useEffect, useRef } from 'react';

import { Icon } from '@/components/ui/Icon';
import { formatNumber } from '@/lib/format';

import { SceneHtml } from './SceneHtml';

/** Duración de la onda que sale del nodo con cada lectura nueva (s). */
const PING_S = 1.6;
const PING_GROW = 9;

/**
 * Un nodo en el croquis: poste, caja del ESP32, antena y una luz que destella con cada
 * lectura que llega. La etiqueta es un botón (también sirve con teclado) que lo selecciona;
 * dice nombre, humedad del suelo y si está regando o tiene alertas, con texto e ícono.
 *
 * @param {{
 *   node: { node_id: string, name: string, x: number, y: number, z: number },
 *   snapshot?: { online: boolean, irrigating: boolean, soil: number | null, readingAt?: string },
 *   selected: boolean,
 *   alertCount: number,
 *   showLabel: boolean,
 *   signal: { on: boolean, opacity: number },
 *   palette: Record<string, import('three').Color>,
 *   onSelect: (nodeId: string) => void,
 *   reduceMotion: boolean,
 * }} props
 */
export function NodeMarker({
  node,
  snapshot,
  selected,
  alertCount,
  showLabel,
  signal,
  palette,
  onSelect,
  reduceMotion,
}) {
  const led = useRef(null);
  const ping = useRef(null);
  const ring = useRef(null);
  const pending = useRef(false);
  const pulseStart = useRef(-Infinity);
  const online = snapshot?.online ?? false;

  // Cada lectura nueva (cambia su hora) dispara un destello y una onda.
  useEffect(() => {
    if (snapshot?.readingAt) pending.current = true;
  }, [snapshot?.readingAt]);

  useFrame(({ clock }, delta) => {
    const time = clock.getElapsedTime();
    if (pending.current) {
      pulseStart.current = time;
      pending.current = false;
    }
    const age = (time - pulseStart.current) / PING_S;
    if (led.current) {
      const flash = age < 1 && !reduceMotion ? 1 - age : 0;
      led.current.emissiveIntensity = online ? 0.9 + flash * 2.5 : 0.05;
    }
    if (ping.current) {
      const visible = age < 1 && !reduceMotion;
      ping.current.visible = visible;
      ping.current.scale.setScalar(1 + age * PING_GROW);
      ping.current.material.opacity = visible ? (1 - age) * signal.opacity : 0;
    }
    if (ring.current && !reduceMotion) ring.current.rotation.z += delta * 0.6;
  });

  const soil = snapshot?.soil;
  return (
    <group position={[node.x, node.y, node.z]}>
      <mesh position={[0, 1.5, 0]} castShadow>
        <cylinderGeometry args={[0.07, 0.09, 3, 6]} />
        <meshStandardMaterial color={palette.structure} roughness={0.6} />
      </mesh>
      <mesh position={[0, 2.35, 0]} castShadow>
        <boxGeometry args={[0.75, 0.55, 0.35]} />
        <meshStandardMaterial color={palette.node} roughness={0.5} />
      </mesh>
      <mesh position={[0.25, 3.15, 0]}>
        <cylinderGeometry args={[0.025, 0.025, 1, 4]} />
        <meshStandardMaterial color={palette.pipe} />
      </mesh>
      <mesh position={[0, 2.4, 0.19]}>
        <sphereGeometry args={[0.12, 10, 8]} />
        <meshStandardMaterial
          ref={led}
          color={online ? palette.nodeOnline : palette.nodeOffline}
          emissive={online ? palette.nodeOnline : palette.nodeOffline}
        />
      </mesh>
      <mesh
        position={[0, 2, 0]}
        visible={false}
        onClick={(event) => {
          event.stopPropagation();
          onSelect(node.node_id);
        }}
        onPointerOver={() => (document.body.style.cursor = 'pointer')}
        onPointerOut={() => (document.body.style.cursor = '')}
      >
        <cylinderGeometry args={[3, 3, 5, 8]} />
      </mesh>
      {selected && (
        <mesh ref={ring} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.25, 0]}>
          <ringGeometry args={[3.2, 3.9, 6]} />
          <meshBasicMaterial color={palette.select} transparent opacity={0.9} />
        </mesh>
      )}
      {signal.on && (
        <mesh ref={ping} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.3, 0]}>
          <ringGeometry args={[0.9, 1.1, 32]} />
          <meshBasicMaterial color={palette.water} transparent depthWrite={false} />
        </mesh>
      )}
      {showLabel && (
        <SceneHtml position={[0, 5.4, 0]} zIndex={20}>
          <button
            type="button"
            className={[
              'scene-label',
              selected && 'is-selected',
              !online && 'is-offline',
              snapshot?.irrigating && 'is-irrigating',
            ]
              .filter(Boolean)
              .join(' ')}
            onClick={() => onSelect(node.node_id)}
          >
            <span className="scene-label__dot" aria-hidden="true" />
            <strong>{node.name}</strong>
            <span className="tabular">
              {typeof soil === 'number' ? `${formatNumber(soil, 1)} %` : 'Sin dato'}
            </span>
            {snapshot?.irrigating && (
              <span className="scene-label__flag">
                <Icon name="drop" size={12} /> Regando
              </span>
            )}
            {alertCount > 0 && (
              <span className="scene-label__alert">
                <Icon name="alert" size={12} /> {alertCount}
              </span>
            )}
          </button>
        </SceneHtml>
      )}
    </group>
  );
}
