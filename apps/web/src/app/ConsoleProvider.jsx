import { useCallback, useEffect, useMemo, useState } from 'react';

import { ConsoleContext } from '@/hooks/useConsole';
import { useNow } from '@/hooks/useNow';
import { initialLayers } from '@/lib/stageLayers';
import { PLAYBACK_SPEEDS, getRange } from '@/lib/timeline';

/** Cada cuánto avanza la reproducción: 10 veces por segundo se ve fluido y no satura React. */
const PLAYBACK_TICK_MS = 100;

/**
 * Provee el estado de la consola (hooks/useConsole.js). La línea de tiempo arranca en vivo;
 * al arrastrarla o reproducir pasa a mirar el pasado y vuelve sola a «en vivo» cuando la
 * reproducción alcanza el presente.
 *
 * @param {{ children: import('react').ReactNode }} props
 */
export function ConsoleProvider({ children }) {
  const now = useNow();
  const [selectedNodeId, setSelectedNodeId] = useState(null);
  const [focusRequest, setFocusRequest] = useState(null);
  const [layers, setLayers] = useState(initialLayers);
  const [view, setView] = useState('3d');
  const [nodeView, setNodeView] = useState(null);
  const [range, setRangeValue] = useState('24h');
  const [replayAt, setReplayAt] = useState(null);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(PLAYBACK_SPEEDS[2].value);

  const live = replayAt === null;
  // Al alcanzar el presente la reproducción termina sola y la consola queda en vivo.
  const isPlaying = playing && !live;

  useEffect(() => {
    if (!isPlaying) return undefined;
    const timer = setInterval(() => {
      setReplayAt((current) => {
        if (current === null) return null;
        const next = current + PLAYBACK_TICK_MS * speed;
        return next < Date.now() ? next : null;
      });
    }, PLAYBACK_TICK_MS);
    return () => clearInterval(timer);
  }, [isPlaying, speed]);

  const selectNode = useCallback((nodeId, { focus = true } = {}) => {
    setSelectedNodeId(nodeId);
    if (nodeId && focus) setFocusRequest({ nodeId, nonce: Date.now() });
  }, []);

  const seek = useCallback(
    (at) => setReplayAt(at >= Date.now() ? null : Math.max(at, Date.now() - getRange(range).ms)),
    [range],
  );

  const togglePlay = useCallback(() => {
    // Desde «en vivo» no hay nada que reproducir: se arranca desde el inicio de la ventana.
    if (!isPlaying && live) setReplayAt(Date.now() - getRange(range).ms);
    setPlaying(!isPlaying);
  }, [isPlaying, live, range]);

  const value = useMemo(
    () => ({
      selectedNodeId,
      selectNode,
      focusRequest,
      layers,
      toggleLayer: (key) =>
        setLayers((current) => ({ ...current, [key]: { ...current[key], on: !current[key].on } })),
      setLayerOpacity: (key, opacity) =>
        setLayers((current) => ({ ...current, [key]: { ...current[key], opacity } })),
      view,
      setView,
      nodeView,
      openNodeView: (nodeId) => {
        selectNode(nodeId, { focus: false });
        setNodeView(nodeId);
      },
      closeNodeView: () => setNodeView(null),
      timeline: { range, live, at: live ? now : replayAt, playing: isPlaying, speed },
      setRange: (next) => {
        setRangeValue(next);
        setReplayAt(null);
        setPlaying(false);
      },
      seek,
      goLive: () => {
        setReplayAt(null);
        setPlaying(false);
      },
      togglePlay,
      setSpeed,
    }),
    [
      selectedNodeId,
      selectNode,
      focusRequest,
      layers,
      view,
      nodeView,
      range,
      live,
      now,
      replayAt,
      isPlaying,
      speed,
      seek,
      togglePlay,
    ],
  );

  return <ConsoleContext.Provider value={value}>{children}</ConsoleContext.Provider>;
}
