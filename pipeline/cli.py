"""CLI entry point for automated German mascot video generation via HyperFrames + FFmpeg."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from pipeline.composer import build_hyperframes_project
from pipeline.ffmpeg_post import post_process
from pipeline.subtitles import TimedLine, split_caption_chunks, write_ass, write_srt
from pipeline.tts import (
    DEFAULT_GERMAN_VOICE,
    DEFAULT_PIPER_GERMAN_VOICE,
    concat_wavs,
    extract_energy_envelope,
    generate_silent_wav,
    measure_audio_duration,
    synthesize_scene,
)


def _run_npx(args: list[str], cwd: Path) -> None:
    npx = shutil.which("npx") or "npx"
    proc = subprocess.run([npx, *args], cwd=str(cwd), capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command `npx {' '.join(args)}` failed (exit {proc.returncode}):\n"
            f"{proc.stdout}\n{proc.stderr}".strip()
        )


def cmd_build(args: argparse.Namespace) -> None:
    script_path = Path(args.script).resolve()
    mascot_path = Path(args.mascot).resolve()
    if not script_path.exists():
        raise FileNotFoundError(f"Script JSON not found: {script_path}")
    if not mascot_path.exists():
        raise FileNotFoundError(f"Mascot image not found: {mascot_path}")

    spec = json.loads(script_path.read_text(encoding="utf-8"))
    width = int(spec.get("width", 1080))
    height = int(spec.get("height", 1920))
    fps = int(spec.get("fps", 30))
    tts_cfg = spec.get("tts", {})
    default_provider = args.provider or tts_cfg.get("provider", "edge")
    default_voice = args.voice or tts_cfg.get("voice", DEFAULT_GERMAN_VOICE)
    default_rate = float(tts_cfg.get("rate", 1.0))
    lang_providers = {
        "vi": {"provider": "vieneu", "voice": "default", "rate": 1.0},
        "de": {"provider": "piper", "voice": DEFAULT_PIPER_GERMAN_VOICE, "rate": 1.0},
        **tts_cfg.get("langProviders", {}),
    }

    work_dir = Path(args.work_dir).resolve()
    hf_dir = work_dir / "hyperframes_project"
    audio_tmp = work_dir / "audio"
    audio_tmp.mkdir(parents=True, exist_ok=True)

    raw_scenes = spec.get("scenes", [])
    if not raw_scenes:
        raise ValueError("Script JSON must contain a non-empty 'scenes' list")

    prepared_scenes: list[dict] = []
    scene_wavs: list[Path] = []
    subtitle_lines: list[TimedLine] = []
    cursor = 0.0
    max_sub_chars = 38 if width <= height else 62

    for idx, sc in enumerate(raw_scenes):
        out_wav = audio_tmp / f"scene_{idx:02d}.wav"
        segments = sc.get("segments")
        if segments:
            seg_wavs: list[Path] = []
            seg_cursor = cursor
            for s_idx, seg in enumerate(segments):
                seg_lang = seg.get("lang", sc.get("lang", "de"))
                lp = lang_providers.get(seg_lang, {})
                seg_provider = args.provider or seg.get("provider", lp.get("provider", default_provider))
                seg_voice = args.voice or seg.get("voice", lp.get("voice", default_voice))
                seg_rate = float(seg.get("rate", lp.get("rate", default_rate)))
                seg_text = seg.get("text", "")
                seg_audio = Path(seg["audioFile"]).resolve() if seg.get("audioFile") else None
                seg_wav_path = audio_tmp / f"scene_{idx:02d}_seg_{s_idx:02d}.wav"

                _, seg_dur = synthesize_scene(
                    text=seg_text,
                    provider=seg_provider,
                    voice=seg_voice,
                    rate=seg_rate,
                    out_wav=seg_wav_path,
                    audio_file=seg_audio,
                    fallback_duration=float(seg.get("duration", 1.5)),
                )
                seg_wavs.append(seg_wav_path)
                if seg_text.strip():
                    subtitle_lines.extend(
                        split_caption_chunks(seg_text, seg_cursor, seg_dur, max_chars=max_sub_chars)
                    )
                seg_cursor += seg_dur

                pause_after = float(seg.get("pauseAfter", 0.25 if s_idx < len(segments) - 1 else 0.0))
                if pause_after > 0:
                    pause_wav = audio_tmp / f"scene_{idx:02d}_pause_{s_idx:02d}.wav"
                    generate_silent_wav(pause_wav, pause_after)
                    seg_wavs.append(pause_wav)
                    seg_cursor += measure_audio_duration(pause_wav)

            concat_wavs(seg_wavs, out_wav)
            wav_path = out_wav
            duration = measure_audio_duration(wav_path)
        else:
            dialogue = sc.get("dialogue", "")
            sc_lang = sc.get("lang")
            lp = lang_providers.get(sc_lang, {}) if sc_lang else {}
            sc_provider = args.provider or sc.get("provider", lp.get("provider", default_provider))
            sc_voice = args.voice or sc.get("voice", lp.get("voice", default_voice))
            sc_rate = float(sc.get("rate", lp.get("rate", default_rate)))
            sc_audio_file = Path(sc["audioFile"]).resolve() if sc.get("audioFile") else None

            wav_path, duration = synthesize_scene(
                text=dialogue,
                provider=sc_provider,
                voice=sc_voice,
                rate=sc_rate,
                out_wav=out_wav,
                audio_file=sc_audio_file,
                fallback_duration=float(sc.get("duration", 2.5)),
            )
            if dialogue.strip():
                subtitle_lines.extend(
                    split_caption_chunks(dialogue, cursor, duration, max_chars=max_sub_chars)
                )

        energy = extract_energy_envelope(wav_path, fps=fps)
        scene_wavs.append(wav_path)

        prepared_scenes.append(
            {
                **sc,
                "wavPath": str(wav_path),
                "duration": duration,
                "energy": energy,
            }
        )
        cursor += duration

    voiceover_wav = work_dir / "voiceover.wav"
    concat_wavs(scene_wavs, voiceover_wav)

    srt_path = write_srt(subtitle_lines, work_dir / "subtitles.srt")
    ass_path = write_ass(subtitle_lines, work_dir / "subtitles.ass", width=width, height=height)

    build_hyperframes_project(
        project_dir=hf_dir,
        mascot_image=mascot_path,
        scenes=prepared_scenes,
        width=width,
        height=height,
        fps=fps,
        title=spec.get("title", "Mascot Video"),
    )

    print("[1/3] Checking HyperFrames composition...")
    _run_npx(["hyperframes", "check"], cwd=hf_dir)

    raw_mp4 = work_dir / "raw.mp4"
    print(f"[2/3] Rendering HyperFrames composition -> {raw_mp4}...")
    _run_npx(["hyperframes", "render", "--output", str(raw_mp4)], cwd=hf_dir)

    out_mp4 = Path(args.out).resolve()
    bgm_path = Path(args.bgm).resolve() if args.bgm else (
        Path(spec["bgm"]).resolve() if spec.get("bgm") else None
    )
    print(f"[3/3] FFmpeg post-processing -> {out_mp4}...")
    probe_info = post_process(
        video_path=raw_mp4,
        voice_wav=voiceover_wav,
        out_mp4=out_mp4,
        bgm_path=bgm_path,
        bgm_volume=float(spec.get("bgmVolume", 0.22)),
        subs_ass=None if args.skip_burn_subs else ass_path,
        subs_srt=srt_path,
    )
    fmt = probe_info.get("format", {})
    print(
        f"Done! Output: {out_mp4} | duration={fmt.get('duration')}s | "
        f"streams={len(probe_info.get('streams', []))}"
    )


def cmd_post(args: argparse.Namespace) -> None:
    probe_info = post_process(
        video_path=Path(args.video).resolve(),
        voice_wav=Path(args.audio).resolve(),
        out_mp4=Path(args.out).resolve(),
        bgm_path=Path(args.bgm).resolve() if args.bgm else None,
        bgm_volume=float(args.bgm_volume),
        subs_ass=Path(args.subs).resolve() if args.subs else None,
        subs_srt=Path(args.srt).resolve() if args.srt else None,
    )
    fmt = probe_info.get("format", {})
    print(f"Post-processed OK: {args.out} | duration={fmt.get('duration')}s")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="pipeline", description="HyperFrames + FFmpeg + Multi-TTS Mascot Pipeline")
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="End-to-end: TTS -> HyperFrames -> FFmpeg post-processing")
    p_build.add_argument("script", help="Path to script JSON")
    p_build.add_argument("--mascot", required=True, help="Path to mascot PNG/JPG/WebP image")
    p_build.add_argument("--bgm", help="Optional background music file (mp3/wav)")
    p_build.add_argument("--provider", choices=["edge", "piper", "openai", "vieneu", "import", "silent"], help="Override TTS provider")
    p_build.add_argument("--voice", help="Override TTS voice ID (e.g. de-DE-KatjaNeural)")
    p_build.add_argument("--work-dir", default="workspace/hf_build", help="Working directory")
    p_build.add_argument("--out", default="workspace/renders/final_de.mp4", help="Final MP4 output path")
    p_build.add_argument("--skip-burn-subs", action="store_true", help="Do not burn ASS subtitles onto video")
    p_build.set_defaults(func=cmd_build)

    p_post = sub.add_parser("post", help="Run FFmpeg post-processing on an existing video + voiceover")
    p_post.add_argument("--video", required=True)
    p_post.add_argument("--audio", required=True)
    p_post.add_argument("--bgm")
    p_post.add_argument("--bgm-volume", default="0.22")
    p_post.add_argument("--subs", help="ASS subtitle file to burn in")
    p_post.add_argument("--srt", help="SRT subtitle file to mux")
    p_post.add_argument("--out", required=True)
    p_post.set_defaults(func=cmd_post)

    parsed = parser.parse_args(argv)
    parsed.func(parsed)
