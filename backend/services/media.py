import io
import json
import math
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np


def binary(name: str) -> str:
    value = shutil.which(name)
    if not value:
        raise RuntimeError(f"{name} is not installed or not on PATH")
    return value


def run_media(arguments: list[str], timeout=180):
    result = subprocess.run(arguments, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"Media command failed: {result.stderr.decode(errors='replace')[-1600:]}")
    return result


def probe(path: Path) -> dict:
    result = run_media([binary("ffprobe"), "-v", "error", "-show_streams", "-show_format",
                        "-of", "json", str(path)])
    return json.loads(result.stdout)


def duration(path: Path) -> float:
    return float(probe(path)["format"]["duration"])


def normalize_audio(source: Path, destination: Path):
    decoded = destination.with_suffix(".decoded.wav")
    try:
        run_media([binary("ffmpeg"), "-y", "-v", "error", "-i", str(source), "-vn",
                   "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(decoded)])
        with wave.open(str(decoded), "rb") as audio:
            samples = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2")
        # FFmpeg 9's loudnorm produces full-scale negative PCM for digital silence.
        if not np.any(samples):
            shutil.copyfile(decoded, destination)
        else:
            run_media([binary("ffmpeg"), "-y", "-v", "error", "-i", str(decoded),
                       "-af", "loudnorm=I=-18:TP=-2:LRA=11", "-ar", "48000", "-ac", "1",
                       "-c:a", "pcm_s16le", str(destination)])
    finally:
        decoded.unlink(missing_ok=True)


def analyze_audio(path: Path) -> tuple[float, list[float]]:
    with wave.open(str(path), "rb") as audio:
        if audio.getsampwidth() != 2 or audio.getnchannels() != 1:
            raise ValueError("Expected 16-bit mono PCM")
        rate = audio.getframerate()
        pcm = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2").astype(float) / 32768
    window = rate // 50
    envelopes = []
    for start in range(0, len(pcm), window):
        chunk = pcm[start:start + window]
        rms = float(np.sqrt(np.mean(chunk * chunk)))
        envelopes.append(rms)
    peak = max(envelopes, default=0)
    values = [round(min(1, max(0, (value - 0.008) / max(0.04, peak * 0.7))), 4)
              for value in envelopes]
    return len(pcm) / rate, values


def caption_cues(text: str, audio_duration: float) -> list[dict]:
    words = text.split()
    if not words or audio_duration <= 0:
        return []
    groups = [words[i:i + 9] for i in range(0, len(words), 9)]
    cursor = 0
    cues = []
    for group in groups:
        start = audio_duration * cursor / len(words)
        cursor += len(group)
        cues.append(dict(start=round(start, 3), end=round(audio_duration * cursor / len(words), 3),
                         text=" ".join(group)))
    return cues


def frame_count(seconds: float, fps: int) -> int:
    return math.ceil(seconds * fps - 1e-8)


def aligned_duration(requested: float, speech: float, fps: int) -> float:
    return frame_count(max(requested, speech + 0.2), fps) / fps


def silent_audio(seconds: float) -> bytes:
    stream = io.BytesIO()
    with wave.open(stream, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(48000)
        audio.writeframes(bytes(round(seconds * 48000) * 2))
    return stream.getvalue()


def subtitle_files(scenes: list[dict], folder: Path):
    def stamp(seconds, vtt=False):
        ms = round(seconds * 1000)
        hours, ms = divmod(ms, 3600000)
        minutes, ms = divmod(ms, 60000)
        secs, ms = divmod(ms, 1000)
        return f"{hours:02}:{minutes:02}:{secs:02}{'.' if vtt else ','}{ms:03}"

    srt, vtt = [], ["WEBVTT\n"]
    offset, index = 0, 1
    for scene in scenes:
        for cue in scene["captions"]:
            start, end = offset + cue["start"], offset + cue["end"]
            srt.append(f"{index}\n{stamp(start)} --> {stamp(end)}\n{cue['text']}\n")
            vtt.append(f"{stamp(start, True)} --> {stamp(end, True)}\n{cue['text']}\n")
            index += 1
        offset += scene["duration"]
    (folder / "subtitles.srt").write_text("\n".join(srt), encoding="utf-8")
    (folder / "subtitles.vtt").write_text("\n".join(vtt), encoding="utf-8")
