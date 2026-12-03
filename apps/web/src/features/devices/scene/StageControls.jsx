import { Icon } from '@/components/ui/Icon';

/** Cuánto acerca o aleja cada toque de los botones (m de la escena). */
const DOLLY_STEP_M = 40;

/**
 * Botones sobre el mapa, como en un visor de terreno: brújula (vuelve a mirar al norte),
 * 2D/3D, acercar, alejar y pantalla completa.
 *
 * @param {{
 *   controlsRef: import('react').RefObject<any>,
 *   view: '3d' | '2d',
 *   onViewChange: (view: '3d' | '2d') => void,
 *   stageRef: import('react').RefObject<HTMLElement>,
 *   reduceMotion: boolean,
 *   canNavigate: boolean,
 * }} props `canNavigate` es falso sin WebGL (croquis 2D de respaldo).
 */
export function StageControls({
  controlsRef,
  view,
  onViewChange,
  stageRef,
  reduceMotion,
  canNavigate,
}) {
  const animate = !reduceMotion;

  function toggleFullscreen() {
    if (document.fullscreenElement) document.exitFullscreen();
    else stageRef.current?.requestFullscreen?.();
  }

  return (
    <>
      {canNavigate && (
        <button
          type="button"
          title="Mirar al norte"
          className="stage-button stage-compass"
          onClick={() => controlsRef.current?.rotateAzimuthTo(0, animate)}
        >
          <Icon name="compass" size={20} />
          <span className="visually-hidden">Mirar al norte</span>
        </button>
      )}
      <div className="stage-toolbar" role="toolbar" aria-label="Controles del mapa">
        {canNavigate && (
          <div className="stage-toggle" role="group" aria-label="Vista">
            {['2d', '3d'].map((option) => (
              <button
                key={option}
                type="button"
                className={view === option ? 'is-active' : undefined}
                aria-pressed={view === option}
                onClick={() => onViewChange(option)}
              >
                {option.toUpperCase()}
              </button>
            ))}
          </div>
        )}
        {canNavigate && (
          <>
            <button
              type="button"
              title="Acercar"
              className="stage-button"
              onClick={() => controlsRef.current?.dolly(DOLLY_STEP_M, animate)}
            >
              <Icon name="plus" size={18} />
              <span className="visually-hidden">Acercar</span>
            </button>
            <button
              type="button"
              title="Alejar"
              className="stage-button"
              onClick={() => controlsRef.current?.dolly(-DOLLY_STEP_M, animate)}
            >
              <Icon name="minus" size={18} />
              <span className="visually-hidden">Alejar</span>
            </button>
          </>
        )}
        <button
          type="button"
          title="Pantalla completa"
          className="stage-button"
          onClick={toggleFullscreen}
        >
          <Icon name="maximize" size={18} />
          <span className="visually-hidden">Pantalla completa</span>
        </button>
      </div>
    </>
  );
}
