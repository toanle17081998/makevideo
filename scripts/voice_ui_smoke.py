"""Headless UI check with explicitly mocked TTS status; never synthesizes or queues audio."""

import argparse
import json
import re

from playwright.sync_api import expect, sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8765")
    args = parser.parse_args()
    payloads, errors = [], []
    delayed_status, pending_status = [False], []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 940})
            page.on("pageerror", lambda error: errors.append(str(error)))
            status = {
                "vieneuReady": True, "piperReady": True,
                "piperVoices": ["de_DE-thorsten-medium", "de_DE-test-female"],
                "defaultPiperVoice": "de_DE-thorsten-medium",
            }
            def tts_status(route):
                if delayed_status[0]:
                    pending_status.append(route)
                else:
                    route.fulfill(json=status)

            page.route("**/api/v1/tts-status", tts_status)

            def capture_preview(route):
                payloads.append(route.request.post_data_json)
                route.fulfill(status=422, json={"detail": "UI smoke fixture: synthesis intentionally blocked"})

            page.route("**/api/v1/shows/preview", capture_preview)
            page.goto(args.base)
            page.wait_for_load_state("networkidle")
            cast = page.locator(".cast-card")
            expect(cast).to_have_count(3)
            expected = [("Hải Đăng", "male"), ("Adam bựa", "cute"), ("Trúc Ly", "female")]
            for idx, (voice, timbre) in enumerate(expected):
                expect(cast.nth(idx).get_by_label("Giọng nói Tiếng Việt riêng", exact=False)).to_have_value(voice)
                expect(cast.nth(idx).get_by_label("Sắc giọng Đức", exact=False)).to_have_value(timbre)
            slider = page.get_by_label("Tốc độ đọc tiếng Đức lượt 3", exact=True)
            expect(slider).to_have_value("0.75")
            slider.press("Home")
            for _ in range(3):
                slider.press("ArrowRight")
            page.get_by_label("Nghỉ sau câu lượt 3", exact=True).fill("0.8")
            cast.nth(2).get_by_label("Mẫu giọng Đức riêng", exact=False).select_option("de_DE-test-female")
            expect(cast.nth(2).get_by_label("Sắc giọng Đức", exact=False)).to_have_value("natural")

            preview = page.get_by_role("button", name=re.compile("Xem Trước Video Ngay"))
            with page.expect_request("**/api/v1/shows/preview"):
                preview.click()
            expect(page.get_by_role("alert")).to_contain_text("synthesis intentionally blocked")
            assert payloads[0]["turns"][2]["rate"] == 0.65
            assert payloads[0]["turns"][2]["pauseAfter"] == 0.8
            assert payloads[0]["cast"][2]["deVoice"] == "de_DE-test-female"
            assert payloads[0]["cast"][2]["deTimbre"] == "natural"
            page.get_by_role("button", name=re.compile("Đọc chậm tất cả câu Đức")).click()
            expect(slider).to_have_value("0.75")
            expect(page.get_by_label("Nghỉ sau câu lượt 3", exact=True)).to_have_value("0.55")
            with page.expect_request("**/api/v1/shows/preview"):
                preview.click()
            assert all(t["rate"] == 0.75 and t["pauseAfter"] == 0.55 for t in payloads[1]["turns"] if t["lang"] == "de")
            assert [t for t in payloads[0]["turns"] if t["lang"] == "vi"] == [t for t in payloads[1]["turns"] if t["lang"] == "vi"]

            # Installed role models should be assigned once without pitch-shifting genuine voices.
            status["piperVoices"] = ["de_DE-thorsten-medium", "de_DE-kerstin-medium", "de_DE-eva_k-x_low"]
            status["rolePiperVoices"] = {
                "female_teacher": "de_DE-kerstin-medium",
                "male_student": "de_DE-thorsten-medium",
                "euno_bot": "de_DE-eva_k-x_low",
            }
            page.reload()
            page.wait_for_load_state("networkidle")
            for idx, model in enumerate(["de_DE-thorsten-medium", "de_DE-eva_k-x_low", "de_DE-kerstin-medium"]):
                expect(cast.nth(idx).get_by_label("Mẫu giọng Đức riêng", exact=False)).to_have_value(model)
                expect(cast.nth(idx).get_by_label("Sắc giọng Đức", exact=False)).to_have_value("natural")

            # The single-model limitation must remain visible, not a claim of independent recordings.
            status["piperVoices"] = ["de_DE-thorsten-medium"]
            status["rolePiperVoices"] = {"male_student": "de_DE-thorsten-medium"}
            page.reload()
            page.wait_for_load_state("networkidle")
            expect(page.get_by_text("Máy hiện có 1 mẫu giọng Đức.", exact=False)).to_be_visible()
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

            status.update(piperReady=False, piperVoices=[], rolePiperVoices={})
            page.reload()
            page.wait_for_load_state("networkidle")
            preview.click()
            expect(page.get_by_role("alert")).to_contain_text("Chưa có mẫu giọng Đức Piper")
            assert len(payloads) == 2, "Missing speech must not silently become a silent preview"

            # A slow readiness response must not overwrite a voice choice already made by the user.
            status.update(piperReady=True, piperVoices=["de_DE-thorsten-medium"],
                          rolePiperVoices={"male_student": "de_DE-thorsten-medium"})
            delayed_status[0] = True
            page.reload(wait_until="domcontentloaded")
            expect(cast).to_have_count(3)
            cast.nth(0).get_by_label("Sắc giọng Đức", exact=False).select_option("warm")
            assert len(pending_status) == 1
            delayed_status[0] = False
            pending_status[0].fulfill(json=status)
            page.wait_for_load_state("networkidle")
            expect(cast.nth(0).get_by_label("Sắc giọng Đức", exact=False)).to_have_value("warm")
            assert not errors, errors
        finally:
            browser.close()
    print(json.dumps({"voiceUi": "passed", "mockedPreviewRequests": len(payloads), "browserErrors": errors}))


if __name__ == "__main__":
    main()
