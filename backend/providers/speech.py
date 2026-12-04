import asyncio
import re
from pathlib import Path

from backend.core.storage import digest
from backend.providers.configuration import secret
from backend.services.fixtures import test_audio
from backend.services.media import normalize_audio, silent_audio
from pipeline.tts import DEFAULT_PIPER_GERMAN_VOICE, _synth_piper, _synth_vieneu


def synthesize(storage, project: dict, scene: dict) -> Path:
    voice = project["voice"]
    provider = voice["provider"]
    if provider == "import":
        if not scene.get("audioAssetId"):
            raise ValueError(f"Import narration for scene: {scene['title']}")
        asset = storage.get("assets", scene["audioAssetId"])
        if asset.get("mime") != "audio/wav":
            raise ValueError("Narration asset must be normalized WAV")
        return storage.path(asset["path"])
    if provider == "demo" and not project["isDemo"]:
        raise ValueError("Synthetic audio is only allowed in explicitly labelled demo projects")
    if provider in ("openai", "edge") and not project["allowExternal"]:
        raise ValueError("Speech text leaves this machine; explicit network permission is required")
    key = digest(dict(text=scene["dialogue"], voice=voice,
                      language=project["language"], version=2,
                      demoDuration=scene["duration"] if provider == "demo" else None))
    destination = storage.path(f"cache/audio/{key}.wav")
    if destination.exists():
        return destination
    raw = storage.path(f"temp/{key}.{'mp3' if provider == 'edge' else 'wav'}")
    if provider == "demo":
        raw.write_bytes(test_audio(max(0.3, scene["duration"] - 0.4)))
    elif not scene["dialogue"].strip():
        raw.write_bytes(silent_audio(0.05))
    elif provider == "openai":
        from openai import OpenAI
        api_key = secret("openai")
        if not api_key:
            raise ValueError("OpenAI API key missing")
        with OpenAI(api_key=api_key, timeout=120, max_retries=1) as client:
            with client.audio.speech.with_streaming_response.create(
                model="gpt-4o-mini-tts", voice=voice["voice"], input=scene["dialogue"],
                response_format="wav", speed=voice["rate"],
            ) as response:
                response.stream_to_file(raw)
    elif provider == "edge":
        import edge_tts
        if not re.fullmatch(r"[a-z]{2}-[A-Z]{2}-[A-Za-z]+Neural", voice["voice"]):
            raise ValueError("Choose a valid Edge voice, e.g. vi-VN-HoaiMyNeural")
        rate = f"{round((voice['rate'] - 1) * 100):+d}%"
        asyncio.run(edge_tts.Communicate(scene["dialogue"], voice["voice"], rate=rate).save(str(raw)))
    elif provider == "piper":
        _synth_piper(scene["dialogue"], voice["voice"] or DEFAULT_PIPER_GERMAN_VOICE, voice["rate"], raw)
    elif provider == "vieneu":
        _synth_vieneu(scene["dialogue"], voice["voice"] or "default", voice["rate"], raw)
    else:
        raise ValueError("Unsupported speech provider")
    try:
        temporary = destination.with_suffix(".partial.wav")
        normalize_audio(raw, temporary)
        temporary.replace(destination)
    finally:
        raw.unlink(missing_ok=True)
    return destination
