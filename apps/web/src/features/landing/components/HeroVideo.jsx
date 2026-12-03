import { useInView, useReducedMotion } from 'motion/react';
import { useEffect, useRef, useState } from 'react';

import videoMp4 from '@/assets/landing/avonitor-demo.mp4';
import videoPoster from '@/assets/landing/avonitor-demo-poster.webp';
import videoWebm from '@/assets/landing/avonitor-demo.webm';
import { Icon } from '@/components/ui/Icon';

import { VIDEO_CHAPTERS } from '../content';

/** Parte del video que debe verse para que siga reproduciéndose. */
const VISIBLE_AMOUNT = 0.25;

const formatClock = (seconds) =>
  `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;

/**
 * Video de la portada: la consola real, grabada con la finca simulada, recorriendo un caso
 * de uso de principio a fin. Arranca solo y sin sonido (no tiene audio), se pausa cuando
 * sale de la pantalla y se puede pausar, adelantar por capítulos o ver en pantalla
 * completa. Con `prefers-reduced-motion` espera a que lo reproduzcan.
 */
export function HeroVideo() {
  const frameRef = useRef(null);
  const videoRef = useRef(null);
  const reduceMotion = useReducedMotion();
  const inView = useInView(frameRef, { amount: VISIBLE_AMOUNT });
  const [playing, setPlaying] = useState(false);
  const [wanted, setWanted] = useState(!reduceMotion);
  const [time, setTime] = useState(0);
  const [duration, setDuration] = useState(0);

  // Se reproduce solo si la persona lo quiere y está a la vista: fuera de ella no gasta.
  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;
    if (wanted && inView) {
      video.play().catch((error) => {
        // El navegador puede bloquear la reproducción automática; queda el botón.
        console.warn('No se pudo reproducir el video de la portada.', error);
        setWanted(false);
      });
    } else {
      video.pause();
    }
  }, [wanted, inView]);

  // Con la página cargada en diferido, el video puede leer su duración mientras React aún
  // arma la página fuera del documento: ese `loadedmetadata` llega a un elemento que React no
  // ha montado y lo descarta. Al montar se lee la duración si ya está.
  useEffect(() => {
    const video = videoRef.current;
    if (video && video.readyState >= HTMLMediaElement.HAVE_METADATA) setDuration(video.duration);
  }, []);

  const chapterIndex = VIDEO_CHAPTERS.findLastIndex((chapter) => chapter.start <= time + 0.05);

  function seek(seconds) {
    const video = videoRef.current;
    video.currentTime = seconds;
    setTime(seconds);
    setWanted(true);
  }

  function seekFromPointer(event) {
    if (!duration) return;
    const box = event.currentTarget.getBoundingClientRect();
    seek(((event.clientX - box.left) / box.width) * duration);
  }

  return (
    <figure ref={frameRef} className="hero-video">
      <div className="hero-video__bar" aria-hidden="true">
        <span className="hero-video__dots">
          <i />
          <i />
          <i />
        </span>
        <span className="hero-video__url">avonitor · Centro de control</span>
        <span className="hero-video__tag">
          <Icon name="video" size={14} /> Producto real · finca simulada
        </span>
      </div>

      <div className="hero-video__screen">
        <video
          ref={videoRef}
          muted
          loop
          playsInline
          preload="metadata"
          poster={videoPoster}
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          onTimeUpdate={(event) => setTime(event.currentTarget.currentTime)}
          onLoadedMetadata={(event) => setDuration(event.currentTarget.duration)}
          aria-label="Recorrido por la consola de AvoNitor: la finca en 3D, los nodos y su kit, alertas, análisis del modelo, riego, histórico y reportes."
        >
          <source src={videoWebm} type="video/webm" />
          <source src={videoMp4} type="video/mp4" />
        </video>
        {!playing && (
          <button type="button" className="hero-video__big-play" onClick={() => setWanted(true)}>
            <Icon name="play" size={28} />
            <span>Ver el recorrido</span>
          </button>
        )}
      </div>

      <figcaption className="hero-video__controls">
        <button
          type="button"
          className="hero-video__button"
          onClick={() => setWanted((value) => !(value && playing))}
          aria-label={playing ? 'Pausar el video' : 'Reproducir el video'}
        >
          <Icon name={playing ? 'pause' : 'play'} size={18} />
        </button>
        <div
          className="hero-video__progress"
          role="slider"
          tabIndex={0}
          aria-label="Avance del video"
          aria-valuemin={0}
          aria-valuemax={Math.round(duration)}
          aria-valuenow={Math.round(time)}
          aria-valuetext={`${formatClock(time)} de ${formatClock(duration)}`}
          onPointerDown={seekFromPointer}
          onKeyDown={(event) => {
            const moves = { ArrowRight: 5, ArrowLeft: -5 };
            if (!(event.key in moves)) return;
            event.preventDefault();
            seek(Math.min(duration, Math.max(0, time + moves[event.key])));
          }}
        >
          <span style={{ width: duration ? `${(time / duration) * 100}%` : 0 }} />
          {duration > 0 &&
            VIDEO_CHAPTERS.map((chapter) => (
              <i key={chapter.start} style={{ left: `${(chapter.start / duration) * 100}%` }} />
            ))}
        </div>
        <span className="hero-video__time tabular">
          {formatClock(time)} / {formatClock(duration)}
        </span>
        <button
          type="button"
          className="hero-video__button"
          onClick={() => videoRef.current?.requestFullscreen?.()}
          aria-label="Ver en pantalla completa"
        >
          <Icon name="maximize" size={18} />
        </button>
      </figcaption>

      <ol className="hero-video__chapters" aria-label="Capítulos del video">
        {VIDEO_CHAPTERS.map((chapter, index) => (
          <li key={chapter.start}>
            <button
              type="button"
              className={index === chapterIndex ? 'hero-chapter is-active' : 'hero-chapter'}
              aria-current={index === chapterIndex ? 'true' : undefined}
              onClick={() => seek(chapter.start)}
            >
              <span className="hero-chapter__time tabular">{formatClock(chapter.start)}</span>
              {chapter.title}
            </button>
          </li>
        ))}
      </ol>
    </figure>
  );
}
