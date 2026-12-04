"""Shared speech defaults for bilingual lessons and character dialogue."""

import re

DEFAULT_DE_RATE = 0.75
DEFAULT_DE_PAUSE = 0.55

GERMAN_ROLE_MODELS = {
    "female_teacher": "de_DE-kerstin-medium",
    "male_student": "de_DE-thorsten-medium",
    "euno_bot": "de_DE-eva_k-x_low",
}

ROLE_VOICES = {
    "female_teacher": {"viVoice": "Trúc Ly", "deTimbre": "female"},
    "male_student": {"viVoice": "Hải Đăng", "deTimbre": "male"},
    "euno_bot": {"viVoice": "Adam bựa", "deTimbre": "cute"},
    "custom": {"viVoice": "Trúc Ly", "deTimbre": "female"},
}


def spoken_text(text: str, lang: str) -> str:
    """Apply TTS-only pronunciation without changing displayed brand spelling."""
    name = "Oi Nô" if lang.startswith("vi") else "Oino"
    return re.sub(r"\bEUNO\b", name, text, flags=re.IGNORECASE)


def resolve_actor_voice(actor: dict, lang: str, provider: str, de_base_voice: str) -> str:
    defaults = ROLE_VOICES.get(actor.get("rolePreset"), ROLE_VOICES["custom"])
    timbre = actor.get("deTimbre") or defaults["deTimbre"]
    if timbre == "natural" and provider in ("edge", "openai"):
        timbre = defaults["deTimbre"]
    if lang == "vi":
        if provider == "edge":
            return "vi-VN-NamMinhNeural" if timbre in ("male", "warm") else "vi-VN-HoaiMyNeural"
        if provider == "openai":
            return {"male": "onyx", "cute": "shimmer", "warm": "echo"}.get(timbre, "coral")
        return actor.get("viVoice") or defaults["viVoice"]
    selected = actor.get("deVoice") or ""
    piper_model = re.fullmatch(r"[a-z]{2}_[A-Z]{2}-[\w-]+", selected)
    if selected and (provider == "piper" or not piper_model):
        base = selected
    elif provider == "edge":
        base = {"male": "de-DE-ConradNeural", "cute": "de-DE-GiselaNeural", "warm": "de-DE-KillianNeural"}.get(timbre, "de-DE-KatjaNeural")
    elif provider == "openai":
        base = {"male": "onyx", "cute": "shimmer", "warm": "echo"}.get(timbre, "coral")
    else:
        base = de_base_voice
    return f"{base}:{timbre}" if provider == "piper" else base
