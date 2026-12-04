import base64
import io
import json
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pydantic import ValidationError

from backend.api import create_app
from backend.core.models import ShowBuildRequest
from backend.core.storage import Storage
from backend.services.script_parser import analyze_user_script


def image_bytes(color="teal"):
    output = io.BytesIO()
    Image.new("RGB", (80, 120), color).save(output, "PNG")
    return output.getvalue()


def test_script_scene_headers_define_unrestricted_locations_without_speaking_them():
    parsed = analyze_user_script(
        "Chủ đề: Chuyến đi\n"
        "[Cảnh 1: Quầy vé sân bay buổi sáng]\n"
        "Cô Lan: Mình mua vé ở đây nhé.\nBạn Minh [de]: Eine Fahrkarte, bitte!\n"
        "[Cảnh 2: Bên trong tàu vũ trụ trên Sao Hỏa]\n"
        "Bé EUNO: Chúng mình đến nơi rồi!"
    )
    assert [b["name"] for b in parsed["backgrounds"]] == [
        "Quầy vé sân bay buổi sáng", "Bên trong tàu vũ trụ trên Sao Hỏa",
    ]
    assert len(parsed["cast"]) == 3
    assert len(parsed["turns"]) == 3
    assert parsed["turns"][0]["backgroundId"] == parsed["turns"][1]["backgroundId"]
    assert parsed["turns"][2]["backgroundId"] != parsed["turns"][1]["backgroundId"]
    assert all("Cảnh" not in turn["text"] for turn in parsed["turns"])


def test_first_scene_header_is_not_mistaken_for_the_title():
    parsed = analyze_user_script("[Cảnh: Thư viện dưới đáy biển]\nCô Lan: Xin chào!")
    assert parsed["backgrounds"][0]["name"] == "Thư viện dưới đáy biển"
    assert len(parsed["turns"]) == 1


def test_show_background_references_and_required_images():
    request = {
        "cast": [{"id": "a", "name": "A"}],
        "backgrounds": [{"id": "scene_1", "name": "Sân bay", "description": "Sân bay mới"}],
        "turns": [{"speakerId": "a", "text": "Xin chào!", "backgroundId": "scene_1"}],
    }
    assert ShowBuildRequest(**request).backgrounds[0].name == "Sân bay"
    bad = deepcopy(request)
    bad["turns"][0]["backgroundId"] = "missing"
    with pytest.raises(ValidationError):
        ShowBuildRequest(**bad)
    bad = deepcopy(request)
    bad["backgrounds"][0]["mode"] = "image"
    with pytest.raises(ValidationError):
        ShowBuildRequest(**bad)


def test_background_upload_is_sanitized_and_not_a_character(tmp_path):
    store = Storage(tmp_path)
    with TestClient(create_app(store, start_worker=False)) as client:
        response = client.post("/api/v1/backgrounds", files={"file": ("airport.png", image_bytes(), "image/png")})
        assert response.status_code == 201, response.text
        asset = response.json()
        assert asset["source"] == "background-upload"
        assert asset["mime"] == "image/png"
        assert store.path(asset["originalPath"]).read_bytes() == image_bytes()
        assert client.get("/api/v1/characters").json() == []
        invalid = client.post("/api/v1/backgrounds", files={"file": ("evil.svg", b"<svg/>", "image/svg+xml")})
        assert invalid.status_code == 422


def test_model_discovery_and_generation_require_explicit_permission(tmp_path, monkeypatch):
    from backend.services import backgrounds

    monkeypatch.setattr(backgrounds, "_provider_json", lambda *args, **kwargs: pytest.fail("No external request without opt-in"))
    with TestClient(create_app(Storage(tmp_path), start_worker=False)) as client:
        assert client.post("/api/v1/backgrounds/models", json={}).status_code == 422
        assert client.post("/api/v1/backgrounds/generations", json={
            "model": "gpt-image-test", "description": "Sân bay",
        }).status_code == 422


def test_image_model_setting_is_persistent_and_separate_from_script_model(tmp_path, monkeypatch):
    from backend.services import backgrounds

    monkeypatch.setattr(backgrounds, "_provider_json", lambda *args, **kwargs: pytest.fail("Saving settings must not call AI"))
    store = Storage(tmp_path)
    with TestClient(create_app(store, start_worker=False)) as client:
        config = client.get("/api/v1/settings").json()
        assert config["openaiImageModel"] == "gpt-image-2"
        saved = {key: value for key, value in config.items() if not key.startswith("has")}
        saved.update(openaiModel="script-model-kept", openaiImageModel="gpt-image-1.5")
        assert client.put("/api/v1/settings", json=saved).status_code == 200
        saved["openaiImageModel"] = "gpt-image-2"
        response = client.put("/api/v1/settings", json=saved)
        assert response.status_code == 200
        assert response.json()["openaiModel"] == "script-model-kept"
        assert response.json()["openaiImageModel"] == "gpt-image-2"
        assert response.json()["openaiBaseUrl"] == config["openaiBaseUrl"]
        assert response.json()["hasOpenaiKey"] == config["hasOpenaiKey"]
        assert "openaiKey" not in response.json()
        invalid = {**saved, "openaiImageModel": "invalid model\nwith control"}
        assert client.put("/api/v1/settings", json=invalid).status_code == 422
    with TestClient(create_app(Storage(tmp_path), start_worker=False)) as client:
        config = client.get("/api/v1/settings").json()
        assert config["openaiModel"] == "script-model-kept"
        assert config["openaiImageModel"] == "gpt-image-2"


def test_discovery_only_reports_candidates_and_never_creates_images(tmp_path, monkeypatch):
    from backend.services import backgrounds

    monkeypatch.setattr(backgrounds, "secret", lambda _: "test-secret-never-return")
    calls = []

    def provider(method, url, key, payload=None):
        calls.append((method, url, payload))
        return {"data": [{"id": "gpt-image-test"}, {"id": "text-only"}, {"id": "flux-test"}]}

    monkeypatch.setattr(backgrounds, "_provider_json", provider)
    with TestClient(create_app(Storage(tmp_path), start_worker=False)) as client:
        result = client.post("/api/v1/backgrounds/models", json={"allowExternal": True})
    assert result.status_code == 200
    assert [m["id"] for m in result.json()["models"]] == ["gpt-image-test", "flux-test"]
    assert all(m["verified"] is False for m in result.json()["models"])
    assert len(calls) == 1 and calls[0][0] == "GET" and calls[0][1].endswith("/models")
    assert "test-secret-never-return" not in result.text


def test_image_generation_is_one_request_reused_from_local_cache(tmp_path, monkeypatch):
    from backend.services import backgrounds

    monkeypatch.setattr(backgrounds, "secret", lambda _: "test-secret-never-return")
    calls = []

    def provider(method, url, key, payload=None):
        calls.append(payload)
        return {"data": [{"b64_json": base64.b64encode(image_bytes()).decode()}]}

    monkeypatch.setattr(backgrounds, "_provider_json", provider)
    request = {"allowExternal": True, "description": "Quầy vé sân bay Berlin, ban ngày",
               "model": "gpt-image-test", "aspectRatio": "9:16"}
    with TestClient(create_app(Storage(tmp_path), start_worker=False)) as client:
        first = client.post("/api/v1/backgrounds/generations", json=request)
        second = client.post("/api/v1/backgrounds/generations", json=request)
    assert first.status_code == second.status_code == 201, first.text
    assert first.json()["id"] == second.json()["id"]
    assert first.json()["source"] == "background-ai"
    assert len(calls) == 1
    assert calls[0]["n"] == 1
    assert "Quầy vé sân bay Berlin" in calls[0]["prompt"]
    assert "No people" in calls[0]["prompt"]
    assert "test-secret-never-return" not in first.text


def test_no_image_or_url_only_is_not_replaced_with_fake_background(tmp_path, monkeypatch):
    from backend.services import backgrounds

    monkeypatch.setattr(backgrounds, "secret", lambda _: "secret")
    monkeypatch.setattr(backgrounds, "_provider_json", lambda *args, **kwargs: {
        "data": [{"url": "http://127.0.0.1/private-file"}],
    })
    store = Storage(tmp_path)
    with TestClient(create_app(store, start_worker=False)) as client:
        response = client.post("/api/v1/backgrounds/generations", json={
            "allowExternal": True, "description": "Sân bay", "model": "gpt-image-test",
        })
    assert response.status_code == 502
    assert store.list("assets") == []
    assert "private-file" not in response.text


def test_preview_rejects_non_background_assets(tmp_path):
    from backend.services.assets import store_bytes

    store = Storage(tmp_path)
    asset = store_bytes(store, image_bytes(), "png", {"mime": "image/png", "source": "upload"})
    with TestClient(create_app(store, start_worker=False)) as client:
        response = client.post("/api/v1/shows/preview", json={
            "cast": [{"id": "a", "name": "A"}],
            "turns": [{"speakerId": "a", "text": "Xin chào!", "backgroundId": "one"}],
            "backgrounds": [{"id": "one", "name": "A", "description": "", "mode": "image", "assetId": asset["id"]}],
            "viProvider": "silent", "deProvider": "silent",
        })
    assert response.status_code == 422


def test_ai_scene_normalization_keeps_location_until_explicit_change(monkeypatch):
    import httpx
    from backend.services.script_parser import generate_ai_show_script

    parsed = {
        "title": "TEST FIXTURE", "setting": "classroom",
        "backgrounds": [{"id": "one", "name": "Sân bay"}, {"id": "two", "name": "Toa tàu"}],
        "cast": [{"id": "a", "name": "Cô Lan", "rolePreset": "female_teacher"}],
        "turns": [{"speakerId": "a", "text": "TEST", "backgroundId": value}
                  for value in ["one", "two", None, "unknown", "one"]],
    }
    real_client = httpx.Client
    transport = httpx.MockTransport(lambda request: httpx.Response(
        200, json={"choices": [{"message": {"content": json.dumps(parsed)}}]},
    ))
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: real_client(transport=transport, **kwargs))
    result = generate_ai_show_script(raw_text="Test", base_url="https://provider.invalid/v1", model="test", api_key="test")
    assert [turn["backgroundId"] for turn in result["turns"]] == ["one", "two", "two", "two", "one"]


@pytest.mark.parametrize("status,body", [
    (401, b'{"error":"test-secret-never-return"}'),
    (302, b"test-secret-never-return"),
    (200, b"not-json test-secret-never-return"),
    (200, b'["test-secret-never-return"]'),
    (200, b"x" * (2 * 1024 * 1024 + 1)),
])
def test_provider_responses_are_bounded_and_errors_do_not_echo_secrets(monkeypatch, status, body):
    import httpx
    from backend.services import backgrounds

    real_client = httpx.Client
    requests = []

    def provider(request):
        requests.append(request)
        return httpx.Response(status, content=body, headers={"Location": "https://untrusted.invalid"})

    transport = httpx.MockTransport(provider)
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: real_client(transport=transport, **kwargs))
    with pytest.raises(backgrounds.ImageProviderError) as error:
        backgrounds._provider_json("GET", "https://provider.invalid/v1/models", "test-secret-never-return")
    assert "test-secret-never-return" not in str(error.value)
    assert len(requests) == 1
