"""Automated FFmpeg post-processing: loudnorm, BGM sidechain ducking, ASS burn-in, and verification."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from pipeline.tts import is_wav_silent, measure_audio_duration


def _escape_ffmpeg_filter_path(path: Path) -> str:
    """Escape a Windows or POSIX path for FFmpeg filtergraph arguments."""
    posix = path.resolve().as_posix()
    return posix.replace(":", r"\:").replace("'", r"\'")


def verify_mp4(mp4_path: Path) -> dict:
    """Run ffprobe metadata inspection and full FFmpeg decode check."""
    probe_cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_format",
        "-show_streams",
        "-of",
        "json",
        str(mp4_path),
    ]
    probe = subprocess.run(probe_cmd, capture_output=True, text=True, check=False)
    if probe.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {probe.stderr.strip()}")
    info = json.loads(probe.stdout)

    decode_cmd = ["ffmpeg", "-v", "error", "-i", str(mp4_path), "-f", "null", "-"]
    dec = subprocess.run(decode_cmd, capture_output=True, text=True, check=False)
    if dec.returncode != 0:
        raise RuntimeError(f"FFmpeg decode check failed: {dec.stderr.strip()}")
    return info


def post_process(
    *,
    video_path: Path,
    voice_wav: Path,
    out_mp4: Path,
    bgm_path: Path | None = None,
    bgm_volume: float = 0.22,
    subs_ass: Path | None = None,
    subs_srt: Path | None = None,
) -> dict:
    """Apply FFmpeg post-processing to a rendered HyperFrames video and verify output."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    duration = measure_audio_duration(voice_wav)
    silent_voice = is_wav_silent(voice_wav)

    cmd: list[str] = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_path), "-i", str(voice_wav)]
    filter_parts: list[str] = []

    if bgm_path is not None and bgm_path.exists():
        cmd.extend(["-stream_loop", "-1", "-i", str(bgm_path)])
        voice_chain = "[1:a]aresample=48000,aformat=channel_layouts=stereo"
        if not silent_voice:
            voice_chain += ",loudnorm=I=-16:TP=-1.5:LRA=11"
        voice_chain += ",asplit=2[v_sc][v_mix]"
        fade_out_start = max(0.0, duration - 1.0)
        bgm_chain = (
            f"[2:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"atrim=0:{duration:.3f},asetpts=PTS-STARTPTS,"
            f"volume={bgm_volume:.3f},"
            f"afade=t=in:st=0:d=0.6,"
            f"afade=t=out:st={fade_out_start:.3f}:d=1.0[bgm_pre]"
        )
        duck_chain = (
            "[bgm_pre][v_sc]sidechaincompress=threshold=0.02:ratio=6:attack=20:release=250[bgm_ducked];"
            "[v_mix][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]"
        )
        filter_parts.extend([voice_chain, bgm_chain, duck_chain])
        audio_map = "[aout]"
    else:
        voice_chain = "[1:a]aresample=48000,aformat=channel_layouts=stereo"
        if not silent_voice:
            voice_chain += ",loudnorm=I=-16:TP=-1.5:LRA=11"
        voice_chain += "[aout]"
        filter_parts.append(voice_chain)
        audio_map = "[aout]"

    if subs_ass is not None and subs_ass.exists():
        escaped = _escape_ffmpeg_filter_path(subs_ass)
        filter_parts.append(f"[0:v]subtitles='{escaped}'[vout]")
        video_map = "[vout]"
    else:
        video_map = "0:v"

    if subs_srt is not None and subs_srt.exists():
        srt_input_idx = 3 if (bgm_path is not None and bgm_path.exists()) else 2
        cmd.extend(["-i", str(subs_srt)])
    else:
        srt_input_idx = None

    cmd.extend(["-filter_complex", ";".join(filter_parts)])
    cmd.extend(["-map", video_map, "-map", audio_map])
    if srt_input_idx is not None:
        cmd.extend(["-map", f"{srt_input_idx}:0", "-c:s", "mov_text"])

    cmd.extend(
        [
            "-fflags",
            "+genpts",
            "-t",
            f"{duration:.3f}",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]
    )

    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg post-processing failed: {proc.stderr.strip()}")

    return verify_mp4(out_mp4)
