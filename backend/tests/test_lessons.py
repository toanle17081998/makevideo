from fastapi.testclient import TestClient

from backend.api import create_app
from backend.core.storage import Storage
from backend.services.media import silent_audio


def test_lesson_endpoints_and_queue_lifecycle(tmp_path):
    with TestClient(create_app(Storage(tmp_path), start_worker=False)) as client:
        status = client.get("/api/v1/tts-status")
        assert status.status_code == 200
        assert "vieneuReady" in status.json() and "piperReady" in status.json()

        pack = client.get("/api/v1/mascot-pack")
        assert pack.status_code == 200
        items = pack.json()
        assert isinstance(items, list)
        assert all(item["filename"].upper().startswith("EUNO_") for item in items)
        assert client.get("/api/v1/mascot-pack/files/..%2FREADME.md").status_code in (404, 422)
        if items:
            first_file = items[0]["filename"]
            assert client.get(f"/api/v1/mascot-pack/files/{first_file}").status_code == 200
            pack_job = client.post(
                "/api/v1/lessons/jobs",
                json={
                    "title": "Bài EUNO từ thư mục mascot",
                    "mascotFile": first_file,
                    "viProvider": "silent",
                    "deProvider": "silent",
                    "cards": [{"deText": "Guten Morgen!", "viMeaning": "Chào buổi sáng!", "mascotFile": first_file}],
                },
            )
            assert pack_job.status_code == 201

        fixture = client.post("/api/v1/fixtures").json()
        char_id = fixture["character"]["id"]

        # Online TTS without allowExternal must be blocked
        blocked = client.post(
            "/api/v1/lessons/jobs",
            json={
                "title": "Bài test chặn mạng",
                "characterId": char_id,
                "viProvider": "openai",
                "deProvider": "piper",
                "allowExternal": False,
                "cards": [{"deText": "Hallo!", "viMeaning": "Xin chào!"}],
            },
        )
        assert blocked.status_code == 422

        # Upload BGM WAV
        bgm_resp = client.post(
            "/api/v1/bgm",
            files={"file": ("nhac_nen.wav", silent_audio(1.2), "audio/wav")},
        )
        assert bgm_resp.status_code == 201
        bgm_id = bgm_resp.json()["id"]

        # Create offline bilingual lesson job
        created = client.post(
            "/api/v1/lessons/jobs",
            json={
                "title": "Bài 1: Chào hỏi tiếng Đức",
                "characterId": char_id,
                "bgmAssetId": bgm_id,
                "viProvider": "vieneu",
                "deProvider": "piper",
                "cards": [
                    {
                        "badge": "BÀI 1",
                        "title": "Chào hỏi",
                        "deText": "Guten Tag!",
                        "viMeaning": "Xin chào!",
                        "viIntro": "Cùng học câu chào nhé:",
                    }
                ],
            },
        )
        assert created.status_code == 201, created.text
        job = created.json()
        assert job["status"] == "queued"
        assert job["projectTitle"] == "Bài 1: Chào hỏi tiếng Đức"

        # Cancel & Retry
        cancelled = client.post(f"/api/v1/jobs/{job['id']}/cancel")
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "cancelled"

        retried = client.post(f"/api/v1/jobs/{job['id']}/retry")
        assert retried.status_code == 201
        assert retried.json()["id"] != job["id"]

        # Interactive multi-character show validation & lifecycle
        bad_show = client.post(
            "/api/v1/shows/jobs",
            json={
                "title": "Trùng vị trí đứng",
                "setting": "cafe",
                "viProvider": "silent",
                "deProvider": "silent",
                "cast": [
                    {"id": "a", "name": "A", "slot": "left", "rolePreset": "male_student"},
                    {"id": "b", "name": "B", "slot": "left", "rolePreset": "female_teacher"},
                ],
                "turns": [{"speakerId": "a", "lang": "vi", "text": "Xin chào!"}],
            },
        )
        assert bad_show.status_code == 422

        show_resp = client.post(
            "/api/v1/shows/jobs",
            json={
                "title": "Tập 1: Quán Cà Phê Berlin",
                "setting": "cafe",
                "viProvider": "silent",
                "deProvider": "silent",
                "cast": [
                    {"id": "minh", "name": "Bạn Minh", "slot": "left", "rolePreset": "male_student", "viVoice": "Hải Đăng", "deTimbre": "male"},
                    {"id": "lan", "name": "Cô Lan", "slot": "right", "rolePreset": "female_teacher", "viVoice": "Trúc Ly", "deTimbre": "female"},
                ],
                "turns": [
                    {"speakerId": "lan", "lang": "de", "text": "Einen Kaffee, bitte!", "fx": "sparkles", "boardDe": "Einen Kaffee, bitte!", "boardVi": "Cho tôi một ly cà phê!"},
                    {"speakerId": "minh", "lang": "de", "text": "Einen Kaffee, bitte!", "emotion": "joy", "fx": "confetti"},
                ],
            },
        )
        assert show_resp.status_code == 201, show_resp.text
        show_job = show_resp.json()
        assert client.post(f"/api/v1/jobs/{show_job['id']}/cancel").json()["status"] == "cancelled"
        assert client.post(f"/api/v1/jobs/{show_job['id']}/retry").status_code == 201

        # Free-form user script parsing & Live Preview before render
        cast_payload = [
            {"id": "minh", "name": "Bạn Minh", "slot": "left", "rolePreset": "male_student"},
            {"id": "euno", "name": "Bé EUNO", "slot": "center", "rolePreset": "euno_bot"},
            {"id": "lan", "name": "Cô Lan", "slot": "right", "rolePreset": "female_teacher"},
        ]
        parsed = client.post(
            "/api/v1/shows/parse",
            json={
                "rawText": "Chủ đề: Hỏi đường trên phố Berlin\nAnna: Chào Lukas, nhà ga ở đâu nhỉ?\nLukas: Wo ist der Bahnhof? | Nhà ga ở đâu?",
                "mode": "offline",
            },
        )
        assert parsed.status_code == 200, parsed.text
        parsed_body = parsed.json()
        assert parsed_body["setting"] == "berlin_street"
        assert len(parsed_body["cast"]) == 2
        parsed_turns = parsed_body["turns"]
        assert len(parsed_turns) >= 2
        assert any(t["lang"] == "de" and t["boardDe"] == "Wo ist der Bahnhof?" for t in parsed_turns)

        preview_resp = client.post(
            "/api/v1/shows/preview",
            json={
                "title": parsed_body["title"],
                "setting": parsed_body["setting"],
                "viProvider": "silent",
                "deProvider": "silent",
                "cast": parsed_body["cast"],
                "turns": parsed_turns,
            },
        )
        assert preview_resp.status_code == 200, preview_resp.text
        pdata = preview_resp.json()
        assert client.get(pdata["htmlUrl"]).status_code == 200
        assert client.get(pdata["audioUrl"]).status_code == 200
        assert client.get(f"/api/v1/previews/{pdata['previewId']}/..%2Fstudio.sqlite").status_code in (404, 422)
