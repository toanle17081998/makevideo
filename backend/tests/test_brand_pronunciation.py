from copy import deepcopy

import pytest

from backend.core.models import ShowBuildRequest
from backend.core.storage import Storage, digest
from backend.services import lessons
from backend.services.media import silent_audio


@pytest.mark.parametrize(("text", "lang", "expected"), [
    ("Bé EUNO ơi!", "vi", "Bé Oi Nô ơi!"),
    ("Euno và euno.", "vi", "Oi Nô và Oi Nô."),
    ("Hallo EUNO!", "de", "Hallo Oino!"),
    ("XEUNO EUNO2 EUNO_bot", "vi", "XEUNO EUNO2 EUNO_bot"),
])
def test_spoken_brand_name(text, lang, expected):
    from pipeline.voices import spoken_text

    assert spoken_text(text, lang) == expected


def test_speech_plan_changes_audio_not_branding_or_snapshots(tmp_path):
    show = ShowBuildRequest(
        cast=[{"id": "euno", "name": "Bé EUNO", "rolePreset": "euno_bot"}],
        turns=[{"speakerId": "euno", "lang": "vi", "text": "Xin chào EUNO!"}],
    ).model_dump()
    original = deepcopy(show)
    plans, batch = lessons._plan_show_audio(show, tmp_path)
    assert plans[0]["text"] == "Xin chào EUNO!"
    assert plans[0]["speechText"] == batch[0][0] == "Xin chào Oi Nô!"
    old_key = digest({"lang": "vi", "prov": "vieneu", "voice": "Adam bựa", "rate": 1.0,
                      "text": "Xin chào EUNO!", "v": 2})
    assert plans[0]["cachedWav"].name != f"show_{old_key}.wav"
    assert show == original
    unchanged = deepcopy(show)
    unchanged["turns"][0]["text"] = "Xin chào!"
    neutral, _ = lessons._plan_show_audio(unchanged, tmp_path)
    unchanged_key = digest({"lang": "vi", "prov": "vieneu", "voice": "Adam bựa", "rate": 1.0,
                            "text": "Xin chào!", "v": 2})
    assert neutral[0]["cachedWav"].name == f"show_{unchanged_key}.wav"


def test_preview_and_export_speak_alias_but_keep_euno_in_captions(tmp_path, monkeypatch):
    storage = Storage(tmp_path)
    show = ShowBuildRequest(
        cast=[{"id": "lan", "name": "Cô Lan", "rolePreset": "female_teacher"}],
        turns=[{"speakerId": "lan", "lang": "vi", "text": "Xin chào EUNO!"}],
        enableSfx=False, autoBgm=False,
    ).model_dump()
    captured, prepared = [], []

    def batch(items, voices):
        captured.extend(text for text, _ in items)
        for _, destination in items:
            destination.write_bytes(silent_audio(0.3))

    def sfx(path):
        path.write_bytes(silent_audio(0.05))
        return path

    class StageReady(Exception):
        pass

    def stage(**kwargs):
        prepared.append(kwargs["turns"])
        raise StageReady()

    monkeypatch.setattr(lessons, "_batch_vieneu", batch)
    monkeypatch.setattr(lessons, "_resolve_actor_spec", lambda actor: actor)
    monkeypatch.setattr(lessons, "build_interactive_show", stage)
    for name in ("make_pop_sfx", "make_chime_sfx", "make_whoosh_sfx", "make_tada_sfx"):
        monkeypatch.setattr(lessons, name, sfx)
    with pytest.raises(StageReady):
        lessons.prepare_show_preview(storage, show)
    with pytest.raises(StageReady):
        lessons.execute_show_job(storage, "pronunciation_test", show, lambda *_: None, lambda: False)
    assert captured == ["Xin chào Oi Nô!"]
    assert all(turns[0]["text"] == "Xin chào EUNO!" for turns in prepared)
    captions = storage.path("renders/pronunciation_test/captions.srt").read_text(encoding="utf-8")
    assert "EUNO" in captions
    assert "Oi Nô" not in captions
