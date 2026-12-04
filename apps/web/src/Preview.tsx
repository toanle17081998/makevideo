import { useEffect, useRef, useState } from "react";
import { PauseIcon, PlayIcon, ResetIcon } from "@radix-ui/react-icons";
import { drawFrame } from "../../../packages/animation-engine/renderer.js";
import { fileUrl } from "./api";
import type { Asset, Character, Project, Scene } from "./types";

interface Props {
  project: Project; scene: Scene; character: Character; assets: Asset[];
  audioUrl?: string;
}

export default function Preview({ project, scene, character, assets, audioUrl }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const scrub = useRef<HTMLInputElement>(null);
  const label = useRef<HTMLOutputElement>(null);
  const audio = useRef<HTMLAudioElement>(null);
  const images = useRef<Record<string, HTMLImageElement>>({});
  const clock = useRef({ time: Math.min(scene.transition + 0.1, scene.duration / 2), started: 0, startTime: 0 });
  const [playing, setPlaying] = useState(false);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    setReady(false); setError("");
    const load = async () => {
      const loaded: Record<string, HTMLImageElement> = {};
      for (const layer of character.layers) {
        const asset = assets.find(item => item.id === layer.assetId);
        if (!asset) throw new Error("Không tìm thấy asset của layer");
        const image = new Image();
        image.src = fileUrl(asset.path);
        await image.decode();
        loaded[layer.assetId] = image;
      }
      if (alive) { images.current = loaded; setReady(true); }
    };
    load().catch(err => alive && setError(String(err)));
    return () => { alive = false; };
  }, [character, assets]);

  useEffect(() => {
    setPlaying(false);
    clock.current = { time: Math.min(scene.transition + 0.1, scene.duration / 2), started: 0, startTime: 0 };
    if (audio.current) audio.current.currentTime = 0;
  }, [scene.id, audioUrl]);

  useEffect(() => {
    if (!ready) return;
    let handle = 0;
    const render = (now: number) => {
      if (playing) {
        clock.current.time = clock.current.startTime + (now - clock.current.started) / 1000;
        if (clock.current.time >= scene.duration) {
          clock.current.time = scene.duration;
          setPlaying(false);
          audio.current?.pause();
        }
      }
      const time = Math.min(scene.duration, clock.current.time);
      if (canvas.current) drawFrame(canvas.current, scene, { ...character, isDemo: character.isDemo || project.isDemo },
        Math.floor(time * project.fps) / project.fps, images.current);
      if (scrub.current) scrub.current.value = String(time);
      if (label.current) label.current.textContent = `${time.toFixed(2)} / ${scene.duration.toFixed(2)} s`;
      handle = requestAnimationFrame(render);
    };
    handle = requestAnimationFrame(render);
    return () => cancelAnimationFrame(handle);
  }, [ready, playing, scene, character, project.fps, project.isDemo]);

  useEffect(() => {
    if (!audio.current) return;
    if (playing && clock.current.time < scene.audioDuration) {
      audio.current.currentTime = clock.current.time;
      audio.current.play().catch(() => setError("Không phát được audio. Thử nhấn phát lại."));
    } else audio.current.pause();
  }, [playing, audioUrl, scene.audioDuration]);

  const toggle = () => {
    if (!playing) {
      if (clock.current.time >= scene.duration) clock.current.time = 0;
      clock.current.started = performance.now();
      clock.current.startTime = clock.current.time;
    }
    setPlaying(value => !value);
  };

  return <div className="preview">
    <div className="canvas-well">
      {!ready && !error ? <div className="preview-loading">Đang tải layer…</div> : null}
      {error ? <p role="alert" className="error">{error}</p> : null}
      <canvas ref={canvas} width={project.width} height={project.height}
        aria-label="Preview chuyển động mascot" style={{ aspectRatio: `${project.width}/${project.height}` }} />
      <span className="canvas-meta">{project.width} × {project.height} · {project.fps} FPS</span>
    </div>
    <div className="playback">
      <button aria-label={playing ? "Tạm dừng" : "Phát preview"} onClick={toggle} disabled={!ready}>
        {playing ? <PauseIcon /> : <PlayIcon />}
      </button>
      <button aria-label="Về đầu cảnh" onClick={() => { setPlaying(false); clock.current.time = 0; }}>
        <ResetIcon />
      </button>
      <input ref={scrub} type="range" aria-label="Vị trí frame" min="0" max={scene.duration}
        step={1 / project.fps} defaultValue="0" onChange={event => {
          clock.current.time = Number(event.target.value);
          clock.current.started = performance.now();
          clock.current.startTime = clock.current.time;
          if (audio.current) audio.current.currentTime = Math.min(clock.current.time, scene.audioDuration);
        }} />
      <output ref={label} className="timecode">0.00 / {scene.duration.toFixed(2)} s</output>
    </div>
    {audioUrl ? <audio ref={audio} src={audioUrl} preload="auto" /> : null}
    {!audioUrl ? <p className="preview-note">Preview chuyển động. Render hoặc import WAV để nghe audio và xem khẩu hình.</p> : null}
  </div>;
}
