from copy import deepcopy
from pathlib import Path

import pytest

from backend.core.models import CastActor, DialogueTurn, ShowBuildRequest
from backend.core.storage import Storage
from backend.services import lessons
from backend.services.media import silent_audio
from backend.services.script_parser import parse_user_script


def make_cast():
    return [
        {"id": "lan", "name": "Cô Lan", "slot": "right", "rolePreset": "female_teacher"},
        {"id": "minh", "name": "Bạn Minh", "slot": "left", "rolePreset": "male_student"},
        {"id": "euno", "name": "Bé EUNO", "slot": "center", "rolePreset": "euno_bot"},
    ]


def test_cast_defaults_give_each_role_its_own_voice():
    cast = [CastActor(**actor) for actor in make_cast()]
    assert [a.viVoice for a in cast] == ["Trúc Ly", "Hải Đăng", "Adam bựa"]
    assert [a.deTimbre for a in cast] == ["female", "male", "cute"]
    custom = CastActor(**make_cast()[1], viVoice="Thiện Minh", deTimbre="warm")
    assert (custom.viVoice, custom.deTimbre) == ("Thiện Minh", "warm")


def test_german_turn_defaults_are_slow_with_a_clear_pause():
    german = DialogueTurn(speakerId="lan", lang="de", text="Guten Morgen!")
    vietnamese = DialogueTurn(speakerId="lan", lang="vi", text="Xin chào!")
    assert (german.rate, german.pauseAfter) == (0.75, 0.55)
    assert (vietnamese.rate, vietnamese.pauseAfter) == (1.0, 0.26)
    explicit = DialogueTurn(speakerId="lan", lang="de", text="Hallo!", rate=1.1, pauseAfter=0)
    assert (explicit.rate, explicit.pauseAfter) == (1.1, 0)


@pytest.mark.parametrize("script", [
    "1. Guten Morgen! - Chào buổi sáng!",
    "Cô Lan [de]: Guten Morgen!\nBạn Minh [de]: Guten Morgen!",
])
def test_parsed_german_uses_learning_pace(script):
    german = [t for t in parse_user_script(script, make_cast()) if t["lang"] == "de"]
    assert german
    assert all(t["rate"] == 0.75 and t["pauseAfter"] == 0.55 for t in german)


def test_actor_german_model_and_timbre_are_independent():
    from pipeline.voices import resolve_actor_voice

    assert resolve_actor_voice({"deVoice": "de_DE-test-medium", "deTimbre": "natural"}, "de", "piper", "base") == "de_DE-test-medium:natural"
    assert resolve_actor_voice({"deTimbre": "cute"}, "de", "piper", "base") == "base:cute"
    edge = [resolve_actor_voice(CastActor(**a).model_dump(), "de", "edge", "base") for a in make_cast()]
    openai = [resolve_actor_voice(CastActor(**a).model_dump(), "de", "openai", "base") for a in make_cast()]
    assert len(set(edge)) == len(set(openai)) == 3


@pytest.mark.parametrize(("provider", "expected"), [
    ("piper", "de_DE-kerstin-medium:natural"),
    ("edge", "de-DE-KatjaNeural"),
    ("openai", "coral"),
])
def test_installed_piper_recommendation_does_not_leak_into_cloud_voice(provider, expected):
    from pipeline.voices import resolve_actor_voice

    actor = {"rolePreset": "female_teacher", "deVoice": "de_DE-kerstin-medium", "deTimbre": "natural"}
    assert resolve_actor_voice(actor, "de", provider, "base") == expected


@pytest.mark.parametrize(("provider", "voice"), [
    ("edge", "de-DE-AmalaNeural"), ("openai", "nova"),
])
def test_explicit_cloud_voice_is_preserved(provider, voice):
    from pipeline.voices import resolve_actor_voice

    actor = {"rolePreset": "female_teacher", "deVoice": voice, "deTimbre": "natural"}
    assert resolve_actor_voice(actor, "de", provider, "base") == voice


def test_preview_and_export_share_per_actor_speech_and_cache(tmp_path, monkeypatch):
    storage = Storage(tmp_path)
    cast = make_cast()
    cast[0].update(deVoice="de_DE-test-female", deTimbre="natural")
    show = ShowBuildRequest(
        viProvider="silent", deProvider="piper", cast=cast,
        enableSfx=False, autoBgm=False,
        turns=[{"speakerId": a["id"], "lang": "de", "text": "Guten Morgen!"} for a in cast],
    ).model_dump()
    original = deepcopy(show)
    calls, built = [], []

    def fake_synthesize(**kwargs):
        calls.append((kwargs["voice"], kwargs["rate"]))
        kwargs["out_wav"].write_bytes(silent_audio(0.2 / kwargs["rate"]))

    def fake_sfx(path):
        path.write_bytes(silent_audio(0.05))
        return path

    class StageReady(Exception):
        pass

    def capture_stage(**kwargs):
        built.append(kwargs["turns"])
        raise StageReady()

    monkeypatch.setattr(lessons, "synthesize_scene", fake_synthesize)
    monkeypatch.setattr(lessons, "_resolve_actor_spec", lambda actor: actor)
    monkeypatch.setattr(lessons, "build_interactive_show", capture_stage)
    for name in ("make_pop_sfx", "make_chime_sfx", "make_whoosh_sfx", "make_tada_sfx"):
        monkeypatch.setattr(lessons, name, fake_sfx)

    with pytest.raises(StageReady):
        lessons.prepare_show_preview(storage, show)
    assert calls == [
        ("de_DE-test-female:natural", 0.75),
        ("de_DE-thorsten-medium:male", 0.75),
        ("de_DE-thorsten-medium:cute", 0.75),
    ]
    with pytest.raises(StageReady):
        lessons.execute_show_job(storage, "test", show, lambda *_: None, lambda: False)
    assert len(calls) == 3
    assert [
        (t["speakerId"], t["duration"], t["energy"]) for t in built[0]
    ] == [(t["speakerId"], t["duration"], t["energy"]) for t in built[1]]
    assert show == original
    changed = deepcopy(show)
    changed["turns"][0]["rate"] = 0.65
    with pytest.raises(StageReady):
        lessons.prepare_show_preview(storage, changed)
    assert calls[-1] == ("de_DE-test-female:natural", 0.65)
    assert len(calls) == 4


def test_tts_status_lists_only_installed_models(tmp_path, monkeypatch):
    monkeypatch.setattr(lessons, "PIPER_MODELS_DIR", tmp_path)
    empty = lessons.tts_readiness()
    assert empty["piperReady"] is False
    assert empty["piperVoices"] == []
    for name in ("de_DE-thorsten-medium", "de_DE-other-medium"):
        (tmp_path / f"{name}.onnx").touch()
        (tmp_path / f"{name}.onnx.json").write_text('{"language":{"code":"de_DE"}}')
    assert lessons.tts_readiness()["defaultPiperVoice"] == "de_DE-thorsten-medium"


def test_foreign_or_invalid_model_cannot_enable_german_speech(tmp_path, monkeypatch):
    monkeypatch.setattr(lessons, "PIPER_MODELS_DIR", tmp_path)
    for name, config in [
        ("en_US-test-medium", '{"language":{"code":"en_US"}}'),
        ("de_DE-invalid", "not-json"),
        ("de_DE-wrong-language", '{"language":{"code":"en_US"}}'),
    ]:
        (tmp_path / f"{name}.onnx").touch()
        (tmp_path / f"{name}.onnx.json").write_text(config)
    status = lessons.tts_readiness()
    assert not status["piperReady"]
    assert status["piperVoices"] == []
    assert status["rolePiperVoices"] == {}


def test_recommended_role_models_are_only_reported_when_installed(tmp_path, monkeypatch):
    from pipeline.voices import GERMAN_ROLE_MODELS

    monkeypatch.setattr(lessons, "PIPER_MODELS_DIR", tmp_path)
    for name in GERMAN_ROLE_MODELS.values():
        (tmp_path / f"{name}.onnx").touch()
        (tmp_path / f"{name}.onnx.json").write_text('{"language":{"code":"de_DE"}}')
    assert lessons.tts_readiness()["rolePiperVoices"] == GERMAN_ROLE_MODELS


def test_vietnamese_plans_and_pause_only_cache_changes(tmp_path):
    show = ShowBuildRequest(
        cast=make_cast(),
        turns=[{"speakerId": a["id"], "lang": "vi", "text": "Xin chào!"} for a in make_cast()],
    ).model_dump()
    plans, batch = lessons._plan_show_audio(show, tmp_path)
    assert [p["voice"] for p in plans] == [v[2] for v in batch] == ["Trúc Ly", "Hải Đăng", "Adam bựa"]
    changed = deepcopy(show)
    changed["turns"][0]["pauseAfter"] = 1.2
    paused, _ = lessons._plan_show_audio(changed, tmp_path)
    assert paused[0]["cachedWav"] == plans[0]["cachedWav"]
    changed["cast"][0]["viVoice"] = "Ngọc Huyền"
    override, _ = lessons._plan_show_audio(changed, tmp_path)
    assert override[0]["voice"] == "Ngọc Huyền"
    assert override[0]["cachedWav"] != plans[0]["cachedWav"]
    assert override[1:] == paused[1:]


def test_local_piper_slow_audio_and_profiles(tmp_path):
    pytest.importorskip("piper_tts")
    from pipeline.tts import PIPER_MODELS_DIR, measure_audio_duration, synthesize_scene
    from backend.services.media import binary, run_media

    if not (PIPER_MODELS_DIR / "de_DE-thorsten-medium.onnx").exists():
        pytest.skip("Optional local German model is not installed; no download")
    outputs = {}
    for profile, rate in (("male", 1.0), ("male", 0.75), ("female", 0.75), ("cute", 0.75)):
        path = tmp_path / f"{profile}_{rate}.wav"
        synthesize_scene(
            text="Guten Morgen! Wie geht es dir?", provider="piper",
            voice=f"de_DE-thorsten-medium:{profile}", rate=rate, out_wav=path,
        )
        outputs[(profile, rate)] = path
        run_media([binary("ffmpeg"), "-v", "error", "-i", str(path), "-f", "null", "-"])
    assert measure_audio_duration(outputs[("male", 0.75)]) > measure_audio_duration(outputs[("male", 1.0)]) * 1.2
    assert len({Path(p).read_bytes() for key, p in outputs.items() if key[1] == 0.75}) == 3
