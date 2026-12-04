"""Deterministic procedural Sound Effects (SFX) and gentle acoustic BGM generator (pure stdlib + PCM WAV)."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

SAMPLE_RATE = 48000


def _write_pcm_mono(path: Path, samples: list[float], sample_rate: int = SAMPLE_RATE) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    clamped = [max(-32767, min(32767, int(s * 32767.0))) for s in samples]
    raw = struct.pack(f"<{len(clamped)}h", *clamped)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(raw)
    return path


def make_pop_sfx(path: Path) -> Path:
    """Soft cartoon bubble pop (0.11s) when a speech bubble appears."""
    if path.exists():
        return path
    dur = 0.11
    n = int(dur * SAMPLE_RATE)
    samples: list[float] = []
    phase = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        # Pitch sweeps quickly up from 260 Hz to 640 Hz for a crisp bubble pop
        freq = 260.0 + 380.0 * min(1.0, t / 0.065)
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        env = math.sin(math.pi * min(1.0, t / dur)) * math.exp(-t * 22.0)
        samples.append(math.sin(phase) * env * 0.36)
    return _write_pcm_mono(path, samples)


def make_chime_sfx(path: Path) -> Path:
    """Bright warm bell chime (0.55s) when a new German phrase lights up."""
    if path.exists():
        return path
    dur = 0.55
    n = int(dur * SAMPLE_RATE)
    notes = [(523.25, 0.0), (659.25, 0.06), (783.99, 0.12), (1046.50, 0.18)]
    samples = [0.0] * n
    for freq, offset in notes:
        start_idx = int(offset * SAMPLE_RATE)
        for i in range(start_idx, n):
            t = (i - start_idx) / SAMPLE_RATE
            env = (1.0 - math.exp(-t * 120.0)) * math.exp(-t * 6.5)
            val = math.sin(2.0 * math.pi * freq * t) + 0.25 * math.sin(2.0 * math.pi * freq * 2.0 * t)
            samples[i] += val * env * 0.14
    return _write_pcm_mono(path, samples)


def make_whoosh_sfx(path: Path) -> Path:
    """Gentle airy camera/scene transition whoosh (0.28s)."""
    if path.exists():
        return path
    dur = 0.28
    n = int(dur * SAMPLE_RATE)
    samples: list[float] = []
    # Deterministic pseudo-noise filtered with a moving resonant sweep
    seed = 1337
    prev = 0.0
    prev2 = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        seed = (1103515245 * seed + 12345) & 0x7FFFFFFF
        white = (seed / 1073741824.0) - 1.0
        alpha = 0.08 + 0.22 * math.sin(math.pi * (t / dur))
        prev = prev + alpha * (white - prev)
        prev2 = prev2 + alpha * (prev - prev2)
        env = math.sin(math.pi * (t / dur)) ** 1.6
        tone = 0.35 * math.sin(2.0 * math.pi * (140.0 + 180.0 * (t / dur)) * t)
        samples.append((prev2 * 0.8 + tone * 0.2) * env * 0.28)
    return _write_pcm_mono(path, samples)


def make_tada_sfx(path: Path) -> Path:
    """Cheerful celebratory arpeggio + sparkle (0.75s) for confetti / correct answer."""
    if path.exists():
        return path
    dur = 0.75
    n = int(dur * SAMPLE_RATE)
    notes = [(587.33, 0.0), (739.99, 0.08), (880.0, 0.16), (1174.66, 0.24), (1479.98, 0.34)]
    samples = [0.0] * n
    for freq, offset in notes:
        start_idx = int(offset * SAMPLE_RATE)
        for i in range(start_idx, n):
            t = (i - start_idx) / SAMPLE_RATE
            env = (1.0 - math.exp(-t * 140.0)) * math.exp(-t * 5.2)
            val = math.sin(2.0 * math.pi * freq * t) + 0.3 * math.sin(2.0 * math.pi * freq * 1.5 * t)
            samples[i] += val * env * 0.13
    return _write_pcm_mono(path, samples)


def make_cheerful_bgm(path: Path, duration: float = 24.0) -> Path:
    """Generate a warm, pleasant acoustic-piano/marimba style background loop (deterministic)."""
    if path.exists():
        return path
    dur = max(8.0, min(90.0, duration))
    n = int(dur * SAMPLE_RATE)
    samples = [0.0] * n
    # Warm C-major / F-major / G-major gentle pluck progression at 104 BPM
    beat = 60.0 / 104.0
    progression = [
        (261.63, [523.25, 659.25, 783.99, 659.25]),  # C
        (220.00, [440.00, 523.25, 659.25, 523.25]),  # Am
        (174.61, [349.23, 440.00, 523.25, 659.25]),  # F
        (196.00, [392.00, 493.88, 587.33, 493.88]),  # G
    ]
    bar_idx = 0
    cursor = 0.0
    while cursor < dur:
        bass_freq, arp = progression[bar_idx % len(progression)]
        # Soft warm bass note on beat 1
        b_start = int(cursor * SAMPLE_RATE)
        b_end = min(n, int((cursor + beat * 3.8) * SAMPLE_RATE))
        for i in range(b_start, b_end):
            t = (i - b_start) / SAMPLE_RATE
            env = (1.0 - math.exp(-t * 60.0)) * math.exp(-t * 1.6)
            samples[i] += math.sin(2.0 * math.pi * bass_freq * t) * env * 0.16

        # Gentle marimba/kalimba plucks on each beat
        for step, note_freq in enumerate(arp):
            n_start = int((cursor + step * beat) * SAMPLE_RATE)
            n_end = min(n, int((cursor + step * beat + beat * 1.6) * SAMPLE_RATE))
            for i in range(n_start, n_end):
                t = (i - n_start) / SAMPLE_RATE
                env = (1.0 - math.exp(-t * 120.0)) * math.exp(-t * 4.2)
                tone = math.sin(2.0 * math.pi * note_freq * t) + 0.18 * math.sin(2.0 * math.pi * note_freq * 2.0 * t)
                samples[i] += tone * env * 0.14

        cursor += beat * 4.0
        bar_idx += 1

    return _write_pcm_mono(path, samples)


def mix_sfx_into_wav(voice_wav: Path, sfx_events: list[dict], out_wav: Path) -> Path:
    """Mix timed mono 48kHz PCM SFX events onto a 48kHz mono PCM voice track."""
    with wave.open(str(voice_wav), "rb") as wf:
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    n = len(raw) // 2
    buf = list(struct.unpack(f"<{n}h", raw[: n * 2]))

    for ev in sfx_events:
        sfx_path = Path(ev["path"])
        if not sfx_path.exists():
            continue
        vol = float(ev.get("volume", 0.45))
        start_sample = max(0, int(round(float(ev["start"]) * sr)))
        with wave.open(str(sfx_path), "rb") as sf:
            s_raw = sf.readframes(sf.getnframes())
        sn = len(s_raw) // 2
        s_samples = struct.unpack(f"<{sn}h", s_raw[: sn * 2])
        end_sample = min(n, start_sample + sn)
        for i in range(start_sample, end_sample):
            mixed = buf[i] + int(s_samples[i - start_sample] * vol)
            buf[i] = max(-32767, min(32767, mixed))

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    packed = struct.pack(f"<{n}h", *buf)
    with wave.open(str(out_wav), "wb") as out_wf:
        out_wf.setnchannels(1)
        out_wf.setsampwidth(2)
        out_wf.setframerate(sr)
        out_wf.writeframes(packed)
    return out_wav

