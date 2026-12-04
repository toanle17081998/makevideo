"""Multi-provider TTS synthesis and audio analysis for HyperFrames mascot videos."""

from __future__ import annotations

import asyncio
import json
import math
import os
import re
import struct
import subprocess
import urllib.error
import urllib.request
import wave
from pathlib import Path

VIENEU_ROOT = Path(os.environ.get("VIENEU_ROOT", r"D:\tool\bili\VieNeu-TTS"))
PIPER_MODELS_DIR = Path(os.environ.get("PIPER_MODELS_DIR", "workspace/models/piper"))
DEFAULT_GERMAN_VOICE = "de-DE-KatjaNeural"
DEFAULT_PIPER_GERMAN_VOICE = "de_DE-thorsten-medium"


def _run_ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed ({' '.join(cmd)}): {proc.stderr.strip()}")


def measure_audio_duration(path: Path) -> float:
    """Return exact audio duration in seconds via ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not proc.stdout.strip():
        raise RuntimeError(f"ffprobe failed for {path}: {proc.stderr.strip()}")
    return float(proc.stdout.strip())


def is_wav_silent(path: Path) -> bool:
    """Check whether a 16-bit PCM WAV contains only near-zero samples."""
    with wave.open(str(path), "rb") as wf:
        frames = wf.readframes(wf.getnframes())
    if not frames:
        return True
    sample_count = len(frames) // 2
    samples = struct.unpack(f"<{sample_count}h", frames[: sample_count * 2])
    return max((abs(s) for s in samples), default=0) < 8


def normalize_to_wav(src: Path, dst: Path, sample_rate: int = 48000) -> Path:
    """Decode any audio file to 48 kHz mono 16-bit PCM WAV with safe loudnorm."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".tmp.wav")
    _run_ffmpeg(["-i", str(src), "-ac", "1", "-ar", str(sample_rate), "-c:a", "pcm_s16le", str(tmp)])
    try:
        if is_wav_silent(tmp):
            tmp.replace(dst)
        else:
            _run_ffmpeg(
                [
                    "-i",
                    str(tmp),
                    "-af",
                    "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ac",
                    "1",
                    "-ar",
                    str(sample_rate),
                    "-c:a",
                    "pcm_s16le",
                    str(dst),
                ]
            )
    finally:
        tmp.unlink(missing_ok=True)
    return dst


def generate_silent_wav(dst: Path, duration: float, sample_rate: int = 48000) -> Path:
    """Create a deterministic silent WAV of exact duration."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    _run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            f"anullsrc=r={sample_rate}:cl=mono",
            "-t",
            f"{max(0.05, duration):.3f}",
            "-c:a",
            "pcm_s16le",
            str(dst),
        ]
    )
    return dst


def _synth_edge(text: str, voice: str, rate: float, out_mp3: Path) -> None:
    import edge_tts

    if not re.fullmatch(r"[a-z]{2}-[A-Z]{2}-[A-Za-z0-9]+Neural", voice):
        raise ValueError(f"Invalid Edge TTS voice '{voice}', e.g. de-DE-KatjaNeural")
    rate_str = f"{round((rate - 1.0) * 100):+d}%"
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(edge_tts.Communicate(text, voice, rate=rate_str).save(str(out_mp3)))


PIPER_PITCH_PRESETS: dict[str, float] = {
    "male": 1.0,
    "female": 1.22,
    "cute": 1.32,
    "warm": 0.94,
}


def _synth_piper(text: str, voice: str, rate: float, out_wav: Path) -> None:
    """Synthesize offline speech using a local Piper ONNX voice model (+ optional timbre profile)."""
    from piper_tts.config import SynthesisConfig
    from piper_tts.voice import PiperVoice

    raw_spec = (voice or DEFAULT_PIPER_GERMAN_VOICE).strip()
    if ":" in raw_spec and not Path(raw_spec).exists():
        voice_name, profile = raw_spec.rsplit(":", 1)
        pitch = PIPER_PITCH_PRESETS.get(profile.lower(), 1.0)
    else:
        voice_name, pitch = raw_spec, 1.0

    candidate = Path(voice_name)
    model_path = candidate if candidate.suffix == ".onnx" and candidate.exists() else PIPER_MODELS_DIR / f"{voice_name}.onnx"
    config_path = Path(f"{model_path}.json")
    if not model_path.exists() or not config_path.exists():
        raise FileNotFoundError(
            f"Piper voice model not found: {model_path} (and .onnx.json). "
            f"Place {voice_name}.onnx and {voice_name}.onnx.json into {PIPER_MODELS_DIR.resolve()} "
            f"or run: .\\.venv\\Scripts\\python -m piper.download_voices {voice_name} --download-dir {PIPER_MODELS_DIR}"
        )

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    piper_voice = PiperVoice.load(model_path, config_path=config_path)
    length_scale = 1.0 / max(0.25, min(2.5, rate))
    syn_cfg = SynthesisConfig(length_scale=length_scale)
    if abs(pitch - 1.0) < 0.01:
        with wave.open(str(out_wav), "wb") as wf:
            piper_voice.synthesize_wav(text, wf, syn_config=syn_cfg)
    else:
        unshifted = out_wav.with_suffix(".unshifted.wav")
        try:
            with wave.open(str(unshifted), "wb") as wf:
                piper_voice.synthesize_wav(text, wf, syn_config=syn_cfg)
            _run_ffmpeg(
                [
                    "-i",
                    str(unshifted),
                    "-af",
                    f"rubberband=pitch={pitch:.3f}:formant=shifted",
                    "-c:a",
                    "pcm_s16le",
                    str(out_wav),
                ]
            )
        finally:
            unshifted.unlink(missing_ok=True)


def _synth_openai(text: str, voice: str, rate: float, out_wav: Path) -> None:
    from openai import OpenAI

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise ValueError("OPENAI_API_KEY environment variable is required for openai TTS")
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with OpenAI(api_key=api_key, timeout=120, max_retries=1) as client:
        with client.audio.speech.with_streaming_response.create(
            model="gpt-4o-mini-tts",
            voice=voice or "coral",
            input=text,
            response_format="wav",
            speed=rate,
        ) as response:
            response.stream_to_file(out_wav)


def _synth_vieneu(text: str, voice: str, rate: float, out_wav: Path) -> None:
    """Synthesize speech via local VieNeu-TTS server or local VieNeu Python env.

    Note: VieNeu-TTS is trained for Vietnamese/English; for German scripts prefer Edge/OpenAI TTS.
    """
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    api_url = os.environ.get("VIENEU_API_URL", "http://127.0.0.1:8000/v1/audio/speech").strip()
    payload = json.dumps(
        {
            "model": "vieneu-tts",
            "input": text,
            "voice": voice or "default",
            "response_format": "wav",
            "speed": rate,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        api_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            out_wav.write_bytes(resp.read())
            return
    except (urllib.error.URLError, TimeoutError):
        pass

    vieneu_python = VIENEU_ROOT / ".venv" / "Scripts" / "python.exe"
    if not vieneu_python.exists():
        raise RuntimeError(
            f"VieNeu-TTS server not reachable at {api_url} and local venv not found at {vieneu_python}"
        )
    runner = (
        "import sys; sys.path.insert(0, sys.argv[3]); "
        "from vieneu import Vieneu; "
        "tts = Vieneu(); "
        "vname = sys.argv[4]; "
        "preset = tts.get_preset_voice(vname) if vname and vname != 'default' else None; "
        "audio = tts.infer(text=sys.argv[1], voice=preset); "
        "tts.save(audio, sys.argv[2])"
    )
    env = os.environ.copy()
    env.setdefault("HF_HUB_OFFLINE", "1")
    proc = subprocess.run(
        [str(vieneu_python), "-c", runner, text, str(out_wav), str(VIENEU_ROOT / "src"), voice or "default"],
        cwd=str(VIENEU_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or not out_wav.exists():
        raise RuntimeError(f"VieNeu-TTS local inference failed: {proc.stderr.strip()}")


def synthesize_scene(
    *,
    text: str,
    provider: str,
    voice: str,
    rate: float,
    out_wav: Path,
    audio_file: Path | None = None,
    fallback_duration: float = 2.0,
) -> tuple[Path, float]:
    """Synthesize or import a scene audio track and return (wav_path, duration_sec)."""
    provider = provider.lower().strip()
    if provider == "import":
        if audio_file is None or not audio_file.exists():
            raise FileNotFoundError(f"Audio file not found for import provider: {audio_file}")
        normalize_to_wav(audio_file, out_wav)
    elif provider == "silent" or not text.strip():
        generate_silent_wav(out_wav, fallback_duration)
    elif provider == "edge":
        tmp_mp3 = out_wav.with_suffix(".raw.mp3")
        try:
            _synth_edge(text, voice or DEFAULT_GERMAN_VOICE, rate, tmp_mp3)
            normalize_to_wav(tmp_mp3, out_wav)
        finally:
            tmp_mp3.unlink(missing_ok=True)
    elif provider == "piper":
        tmp_wav = out_wav.with_suffix(".raw.wav")
        try:
            _synth_piper(text, voice or DEFAULT_PIPER_GERMAN_VOICE, rate, tmp_wav)
            normalize_to_wav(tmp_wav, out_wav)
        finally:
            tmp_wav.unlink(missing_ok=True)
    elif provider == "openai":
        tmp_wav = out_wav.with_suffix(".raw.wav")
        try:
            _synth_openai(text, voice or "coral", rate, tmp_wav)
            normalize_to_wav(tmp_wav, out_wav)
        finally:
            tmp_wav.unlink(missing_ok=True)
    elif provider == "vieneu":
        tmp_wav = out_wav.with_suffix(".raw.wav")
        try:
            _synth_vieneu(text, voice or "default", rate, tmp_wav)
            normalize_to_wav(tmp_wav, out_wav)
        finally:
            tmp_wav.unlink(missing_ok=True)
    else:
        raise ValueError(f"Unsupported TTS provider '{provider}'. Use edge, openai, vieneu, import, or silent.")

    return out_wav, measure_audio_duration(out_wav)


def extract_energy_envelope(wav_path: Path, fps: int = 30) -> list[float]:
    """Return normalized [0.0..1.0] per-frame RMS energy values for deterministic lip-sync."""
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
    if not raw:
        return [0.0]
    total_samples = len(raw) // 2
    samples = struct.unpack(f"<{total_samples}h", raw[: total_samples * 2])
    samples_per_frame = max(1, int(round(sr / fps)))
    rms_values: list[float] = []
    for i in range(0, len(samples), samples_per_frame):
        chunk = samples[i : i + samples_per_frame]
        if not chunk:
            continue
        mean_sq = sum(s * s for s in chunk) / len(chunk)
        rms = math.sqrt(mean_sq) / 32768.0
        rms_values.append(rms)
    peak = max(rms_values, default=0.0)
    if peak < 1e-4:
        return [0.0 for _ in rms_values]
    # Soft-compress so normal speech maps cleanly into 0.15..1.0
    return [round(min(1.0, (v / peak) ** 0.75), 3) for v in rms_values]


def concat_wavs(wav_paths: list[Path], out_wav: Path) -> Path:
    """Concatenate normalized WAV files in order into a single voiceover track."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    list_file = out_wav.with_suffix(".concat.txt")
    lines = [f"file '{p.resolve().as_posix()}'" for p in wav_paths]
    list_file.write_text("\n".join(lines), encoding="utf-8")
    try:
        _run_ffmpeg(["-f", "concat", "-safe", "0", "-i", str(list_file), "-c:a", "pcm_s16le", str(out_wav)])
    finally:
        list_file.unlink(missing_ok=True)
    return out_wav
