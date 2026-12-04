"""UI fixture test: mocks image API/media, never sends paid image-generation requests."""

import argparse
import io
import json
import re

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from backend.core.models import Settings
from backend.services.media import silent_audio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8765")
    args = parser.parse_args()
    assets, previews, exports, generation_routes = [], [], [], []
    calls, errors = {"models": 0, "generations": 0}, []
    config = {**Settings().model_dump(), "openaiModel": "fixture-script-model",
              "openaiImageModel": "gpt-image-1.5", "hasOpenaiKey": True, "hasGeminiKey": False}
    raster = io.BytesIO()
    Image.new("RGB", (80, 120), "teal").save(raster, "PNG")
    background = {"id": "fixture_background", "path": "fixtures/background.png",
                  "source": "background-upload", "mime": "image/png", "name": "OFFLINE UI FIXTURE"}
    generated = {**background, "id": "fixture_generated", "source": "background-ai", "name": "MOCK AI OUTPUT · NOT REAL GENERATION"}
    parsed = {
        "title": "OFFLINE BACKGROUND UI FIXTURE", "setting": "classroom",
        "cast": [{"id": "a", "name": "Cô Lan", "slot": "right", "rolePreset": "female_teacher",
                  "viVoice": "Trúc Ly", "deTimbre": "natural", "deVoice": "de_DE-kerstin-medium"}],
        "backgrounds": [
            {"id": "one", "name": "Quầy vé sân bay", "description": "Sân bay buổi sáng", "mode": "template", "assetId": None},
            {"id": "two", "name": "Toa tàu", "description": "Bên trong toa tàu", "mode": "template", "assetId": None},
        ],
        "turns": [
            {"id": f"t{i}", "speakerId": "a", "lang": "vi", "text": "OFFLINE TEST",
             "rate": 1, "emotion": "normal", "fx": "none", "boardDe": "", "boardVi": "", "boardNote": "",
             "pauseAfter": 0.25, "backgroundId": scene}
            for i, scene in enumerate(["one", "two"])
        ],
    }
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 940})
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/api/v1/assets", lambda route: route.fulfill(json=assets))
            page.route("**/api/v1/shows/parse", lambda route: route.fulfill(json=parsed))
            page.route("**/api/v1/jobs", lambda route: route.fulfill(json=[]))
            def settings(route):
                if route.request.method == "PUT":
                    submitted = route.request.post_data_json
                    assert "openaiKey" not in submitted and "geminiKey" not in submitted
                    config.update(submitted)
                route.fulfill(json=config)

            page.route("**/api/v1/settings", settings)
            page.route("**/fixtures/background.png", lambda route: route.fulfill(body=raster.getvalue(), content_type="image/png"))
            page.route("**/TEST_FIXTURE_STAGE.html", lambda route: route.fulfill(
                body="<html><body>OFFLINE UI TEST<script>window.__timelines={'euno-show':{time(){}}}</script></body></html>",
                content_type="text/html",
            ))
            page.route("**/TEST_FIXTURE_SILENCE.wav", lambda route: route.fulfill(body=silent_audio(0.5), content_type="audio/wav"))

            def upload(route):
                assets.append(background)
                route.fulfill(status=201, json=background)

            def models(route):
                calls["models"] += 1
                assert route.request.post_data_json["allowExternal"] is True
                route.fulfill(json={"models": [{"id": "gpt-image-fixture", "verified": False}],
                                    "note": "TEST CANDIDATE · chưa kiểm chứng tạo ảnh"})

            def generation(route):
                calls["generations"] += 1
                assert route.request.post_data_json["allowExternal"] is True
                generation_routes.append(route)

            def preview(route):
                previews.append(route.request.post_data_json)
                route.fulfill(json={
                    "previewId": str(len(previews)), "title": "OFFLINE UI PREVIEW", "width": 1080,
                    "height": 1920, "fps": 30, "duration": 0.5,
                    "htmlUrl": "/TEST_FIXTURE_STAGE.html", "audioUrl": "/TEST_FIXTURE_SILENCE.wav",
                    "bgmUrl": None, "bgmVolume": 0, "subtitles": [],
                })

            def export(route):
                payload = route.request.post_data_json
                exports.append(payload)
                route.fulfill(status=201, json={"id": "fixture_job", "project_id": "lesson_show_fixture",
                                               "projectTitle": payload["title"], "status": "queued", "output": None})

            page.route("**/api/v1/backgrounds", upload)
            page.route("**/api/v1/backgrounds/models", models)
            page.route("**/api/v1/backgrounds/generations", generation)
            page.route("**/api/v1/shows/preview", preview)
            page.route("**/api/v1/shows/jobs", export)
            page.goto(args.base)
            page.wait_for_load_state("networkidle")
            page.get_by_role("button", name="Cấu hình", exact=True).click()
            image_model = page.get_by_label("Model tạo ảnh nền (Images API)", exact=True)
            expect(image_model).to_have_value("gpt-image-1.5")
            image_model.fill("gpt-image-2")
            page.get_by_role("button", name="Lưu cấu hình", exact=True).click()
            expect(page.get_by_text("Đã lưu an toàn.", exact=True)).to_be_visible()
            assert config["openaiModel"] == "fixture-script-model"
            assert config["openaiImageModel"] == "gpt-image-2"
            assert calls == {"models": 0, "generations": 0}
            page.reload()
            page.get_by_role("button", name="Cấu hình", exact=True).click()
            expect(image_model).to_have_value("gpt-image-2")
            page.get_by_role("button", name="Xưởng EUNO", exact=True).click()
            page.get_by_label("Nội dung kịch bản", exact=True).fill(
                "[Cảnh 1: Quầy vé sân bay]\nCô Lan: Xin chào!\n[Cảnh 2: Toa tàu]\nCô Lan: Tạm biệt!"
            )
            page.get_by_role("button", name=re.compile("Phân Tích & Tự Dàn Cảnh")).click()
            expect(page.get_by_label("Tên bối cảnh 1", exact=True)).to_have_value("Quầy vé sân bay")
            expect(page.get_by_label("Bối cảnh lượt 2", exact=True)).to_have_value("two")
            assert calls == {"models": 0, "generations": 0}
            page.get_by_label("Tải ảnh nền 1", exact=False).set_input_files({
                "name": "OFFLINE_TEST.png", "mimeType": "image/png", "buffer": raster.getvalue(),
            })
            expect(page.get_by_label("Ảnh đã lưu cho cảnh 1", exact=True)).to_have_value("fixture_background")
            page.get_by_text("AI tạo ảnh nền · Model & quyền kết nối", exact=True).click()
            expect(page.get_by_label("Model tạo ảnh", exact=True)).to_have_value("gpt-image-2")
            expect(page.get_by_role("button", name="Kiểm tra model (không tạo ảnh)", exact=True)).to_be_disabled()
            page.get_by_label("Cho phép gửi mô tả cảnh tới API ảnh", exact=False).check()
            page.get_by_role("button", name="Kiểm tra model (không tạo ảnh)", exact=True).click()
            expect(page.get_by_text("Tìm thấy 1 model ứng viên.", exact=False)).to_be_visible()
            assert calls["generations"] == 0
            page.get_by_label("Model tạo ảnh", exact=True).fill("gpt-image-fixture")
            page.get_by_role("button", name="AI tạo ảnh cho cảnh 2", exact=True).click()
            expect(page.get_by_role("button", name="Đang xử lý ảnh…", exact=True)).to_be_visible()
            preview_button = page.get_by_role("button", name=re.compile("Xem Trước Video Ngay|Cập Nhật Lại Bản Xem Trước"))
            preview_button.click()
            expect(page.get_by_title("EUNO Live Preview", exact=True)).to_be_visible()
            assert len(generation_routes) == 1
            assets.append(generated)
            generation_routes[0].fulfill(status=201, json=generated)
            expect(page.get_by_label("Ảnh đã lưu cho cảnh 2", exact=True)).to_have_value("fixture_generated")
            expect(page.locator(".stale-hint")).to_be_visible()
            export_button = page.get_by_role("button", name=re.compile("Xuất File Video MP4"))
            expect(export_button).to_be_disabled()
            preview_button.click()
            expect(page.locator(".stale-hint")).to_have_count(0)
            export_button.click()
            expect(page.get_by_role("button", name=re.compile("Đang bắt đầu xuất"))).to_have_count(0)
            assert len(previews) == 2 and len(exports) == 1
            assert previews[0]["backgrounds"][1]["mode"] == "template"
            assert previews[1]["backgrounds"] == exports[0]["backgrounds"]
            assert exports[0]["backgrounds"][1]["assetId"] == "fixture_generated"
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert calls == {"models": 1, "generations": 1}
            assert not errors, errors
        finally:
            browser.close()
    print(json.dumps({"backgroundUi": "passed", "externalAiCalls": 0, "mockModelChecks": calls["models"],
                      "mockImageGenerations": calls["generations"], "previewPayloads": len(previews),
                      "exportPayloads": len(exports), "persistedImageModel": config["openaiImageModel"],
                      "browserErrors": errors}))


if __name__ == "__main__":
    main()
