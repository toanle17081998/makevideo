from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

import backend.api as api_module
from backend.core.storage import Storage


@pytest.mark.parametrize("installed", [{}, {"female_teacher": "de_DE-kerstin-medium"}])
def test_script_analysis_assigns_only_installed_role_models(tmp_path, monkeypatch, installed):
    monkeypatch.setattr(api_module, "tts_readiness", lambda: {"rolePiperVoices": installed})
    with TestClient(api_module.create_app(Storage(tmp_path), start_worker=False)) as client:
        response = client.post("/api/v1/shows/parse", json={
            "mode": "offline",
            "rawText": "Cô Lan [de]: Guten Morgen!\nBạn Minh: Em chào cô!\nBé EUNO: Xin chào!",
        })
    assert response.status_code == 200, response.text
    cast = response.json()["cast"]
    teacher = next(actor for actor in cast if actor["rolePreset"] == "female_teacher")
    if installed:
        assert teacher["deVoice"] == "de_DE-kerstin-medium"
        assert teacher["deTimbre"] == "natural"
    else:
        assert not teacher.get("deVoice")
        assert teacher["deTimbre"] == "female"
    assert next(actor for actor in cast if actor["rolePreset"] == "euno_bot")["deTimbre"] == "cute"


def test_script_analysis_preserves_an_explicit_voice(tmp_path, monkeypatch):
    parsed = {
        "title": "Explicit voice",
        "setting": "classroom",
        "cast": [{"id": "lan", "rolePreset": "female_teacher", "deVoice": "de_DE-owned-voice", "deTimbre": "warm"}],
        "turns": [],
    }
    monkeypatch.setattr(api_module, "analyze_user_script", lambda _: deepcopy(parsed))
    monkeypatch.setattr(api_module, "tts_readiness", lambda: {"rolePiperVoices": {"female_teacher": "de_DE-kerstin-medium"}})
    with TestClient(api_module.create_app(Storage(tmp_path), start_worker=False)) as client:
        response = client.post("/api/v1/shows/parse", json={"rawText": "Cô Lan: Xin chào!"})
    assert response.status_code == 200
    assert response.json()["cast"] == parsed["cast"]
