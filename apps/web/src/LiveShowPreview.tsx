import { useEffect, useRef, useState } from "react";
import { PlayIcon, PauseIcon, ReloadIcon } from "@radix-ui/react-icons";

export interface ShowPreviewData {
  previewId: string;
  title: string;
  width: number;
  height: number;
  fps: number;
  duration: number;
  htmlUrl: string;
  audioUrl: string;
  bgmUrl: string | null;
  bgmVolume: number;
  subtitles: { start: number; end: number; text: string }[];
}

interface Props {
  preview: ShowPreviewData;
  showSubtitles: boolean;
}

export default function LiveShowPreview({ preview, showSubtitles }: Props) {
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const voiceRef = useRef<HTMLAudioElement>(null);
  const bgmRef = useRef<HTMLAudioElement>(null);
  const rafRef = useRef<number>(0);

  const [playing, setPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [ready, setReady] = useState(false);

  const syncTimeline = (t: number) => {
    const win = iframeRef.current?.contentWindow as (Window & { __timelines?: Record<string, { time: (sec: number) => void }> }) | null;
    const tl = win?.__timelines?.["euno-show"];
    if (tl && typeof tl.time === "function") {
      tl.time(Math.max(0, Math.min(preview.duration, t)));
    }
  };

  useEffect(() => {
    setPlaying(false);
    setCurrentTime(0);
    setReady(false);
    if (voiceRef.current) {
      voiceRef.current.pause();
      voiceRef.current.currentTime = 0;
    }
    if (bgmRef.current) {
      bgmRef.current.pause();
      bgmRef.current.currentTime = 0;
    }
  }, [preview.previewId]);

  useEffect(() => {
    if (bgmRef.current) {
      bgmRef.current.volume = Math.max(0, Math.min(1, preview.bgmVolume || 0.16));
    }
  }, [preview.bgmVolume, preview.bgmUrl]);

  useEffect(() => {
    if (!playing) {
      window.cancelAnimationFrame(rafRef.current);
      return;
    }
    const tick = () => {
      const audio = voiceRef.current;
      if (audio) {
        const t = audio.currentTime;
        setCurrentTime(t);
        syncTimeline(t);
        if (t >= preview.duration || audio.ended) {
          setPlaying(false);
          if (bgmRef.current) bgmRef.current.pause();
          return;
        }
      }
      rafRef.current = window.requestAnimationFrame(tick);
    };
    rafRef.current = window.requestAnimationFrame(tick);
    return () => window.cancelAnimationFrame(rafRef.current);
  }, [playing, preview.duration]);

  const togglePlay = async () => {
    const voice = voiceRef.current;
    if (!voice) return;
    if (playing) {
      voice.pause();
      bgmRef.current?.pause();
      setPlaying(false);
    } else {
      if (voice.currentTime >= preview.duration - 0.05) {
        voice.currentTime = 0;
        if (bgmRef.current) bgmRef.current.currentTime = 0;
        syncTimeline(0);
      }
      await voice.play().catch(() => {});
      if (bgmRef.current) {
        bgmRef.current.volume = Math.max(0.05, (preview.bgmVolume || 0.18) * 0.65);
        bgmRef.current.play().catch(() => {});
      }
      setPlaying(true);
    }
  };

  const restart = async () => {
    const voice = voiceRef.current;
    if (!voice) return;
    voice.currentTime = 0;
    if (bgmRef.current) bgmRef.current.currentTime = 0;
    setCurrentTime(0);
    syncTimeline(0);
    await voice.play().catch(() => {});
    bgmRef.current?.play().catch(() => {});
    setPlaying(true);
  };

  const handleScrub = (nextT: number) => {
    setCurrentTime(nextT);
    if (voiceRef.current) voiceRef.current.currentTime = nextT;
    if (bgmRef.current && bgmRef.current.duration) {
      bgmRef.current.currentTime = nextT % bgmRef.current.duration;
    }
    syncTimeline(nextT);
  };

  const activeSub = showSubtitles
    ? preview.subtitles.find(s => currentTime >= s.start && currentTime <= s.end)?.text ?? ""
    : "";

  const isPortrait = preview.width <= preview.height;

  // Scale iframe cleanly inside preview box using CSS transform scale via ResizeObserver
  const stageWrapRef = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(0.32);

  useEffect(() => {
    const el = stageWrapRef.current;
    if (!el) return;
    const updateScale = () => {
      const rect = el.getBoundingClientRect();
      if (rect.width > 0 && rect.height > 0) {
        setScale(Math.min(rect.width / preview.width, rect.height / preview.height));
      }
    };
    updateScale();
    const ro = new ResizeObserver(updateScale);
    ro.observe(el);
    return () => ro.disconnect();
  }, [preview.width, preview.height]);

  const fmtTime = (s: number) => {
    const mins = Math.floor(s / 60);
    const secs = Math.floor(s % 60);
    return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  };

  return (
    <div className="live-preview-shell">
      <div
        ref={stageWrapRef}
        className={`live-preview-viewport ${isPortrait ? "portrait" : "landscape"}`}
        onClick={togglePlay}
        title="Bấm để Phát / Tạm dừng xem trước"
      >
        <div
          className="live-preview-scaler"
          style={{
            width: preview.width,
            height: preview.height,
            transform: `scale(${scale})`,
          }}
        >
          <iframe
            ref={iframeRef}
            src={preview.htmlUrl}
            title="EUNO Live Preview"
            width={preview.width}
            height={preview.height}
            onLoad={() => {
              setReady(true);
              syncTimeline(0);
            }}
          />
          {activeSub ? <div className="live-preview-sub">{activeSub}</div> : null}
        </div>
        {!ready ? <div className="preview-loading">Đang mở sân khấu EUNO…</div> : null}
        {ready && !playing && currentTime < 0.05 ? (
          <button type="button" className="big-play-overlay" onClick={e => { e.stopPropagation(); togglePlay(); }}>
            <PlayIcon /> Bấm Xem Trước Có Tiếng
          </button>
        ) : null}
      </div>

      <div className="live-preview-controls">
        <button type="button" className="primary" onClick={togglePlay} aria-label={playing ? "Tạm dừng" : "Phát xem trước"}>
          {playing ? <PauseIcon /> : <PlayIcon />}
          {playing ? "Tạm dừng" : "Phát thử"}
        </button>
        <button type="button" onClick={restart} title="Xem lại từ đầu">
          <ReloadIcon /> Xem lại
        </button>
        <input
          type="range"
          min={0}
          max={preview.duration}
          step={0.03}
          value={Math.min(currentTime, preview.duration)}
          aria-label="Thanh tua xem trước"
          onChange={e => handleScrub(Number(e.target.value))}
        />
        <span className="timecode">
          {fmtTime(currentTime)} / {fmtTime(preview.duration)}
        </span>
      </div>

      <audio
        ref={voiceRef}
        src={preview.audioUrl}
        preload="auto"
        onEnded={() => {
          setPlaying(false);
          bgmRef.current?.pause();
        }}
      />
      {preview.bgmUrl ? <audio ref={bgmRef} src={preview.bgmUrl} loop preload="auto" /> : null}
    </div>
  );
}
