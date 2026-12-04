"""Live browser test. Start `python -m backend` after `npm run build` first."""
import json
from pathlib import Path
from uuid import uuid4

import httpx
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8765"


def main():
    with httpx.Client(base_url=BASE, timeout=60, trust_env=False) as client:
        data = client.post("/api/v1/fixtures").raise_for_status().json()
        project = data["project"]
        project.update(id=uuid4().hex, title=f"E2E export {uuid4().hex[:6]}", revision=0,
                       width=180, height=320, fps=24)
        for scene in project["scenes"]:
            scene["duration"] = 0.6
        project = client.post("/api/v1/projects", json=project).raise_for_status().json()
    screenshots = ROOT / "docs/screenshots"
    screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 940}, device_scale_factor=1)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(BASE)
        page.wait_for_load_state("networkidle")
        page.get_by_role("button", name="Dự án", exact=True).click()
        page.get_by_role("button", name=project["title"], exact=False).click()
        expect(page.get_by_label("Tên cảnh", exact=True)).to_be_visible()
        page.get_by_label("Tên cảnh", exact=True).fill("Xin chào từ E2E")
        page.get_by_role("button", name="Lưu", exact=True).click()
        expect(page.locator(".banner[role='status']")).to_contain_text("Đã lưu project")
        expect(page.get_by_role("button", name="Phát preview", exact=True)).to_be_enabled()
        slider = page.get_by_label("Vị trí frame", exact=True)
        slider.press("Home")
        for _ in range(6):
            slider.press("ArrowRight")
        page.screenshot(path=str(screenshots / "editor.png"), full_page=True)
        canvas = page.locator("canvas")
        first = canvas.evaluate("(c) => c.toDataURL()")
        slider.press("ArrowRight")
        page.wait_for_function("(previous) => document.querySelector('canvas').toDataURL() !== previous", arg=first)
        second = canvas.evaluate("(c) => c.toDataURL()")
        assert first != second, "Preview must move, not remain a static image"
        page.get_by_role("button", name="Xuất MP4", exact=True).click()
        job_card = page.locator("article.job").filter(has_text=project["title"]).first
        expect(job_card.locator(".job-status")).to_have_text("completed", timeout=120000)
        expect(job_card.locator("video")).to_be_visible()
        player = job_card.locator("video")
        player.evaluate("video => { video.muted = true; return video.play(); }")
        page.wait_for_function("video => video.currentTime > 0.1", arg=player.element_handle())
        player.evaluate("video => video.pause()")
        page.screenshot(path=str(screenshots / "render-queue.png"), full_page=True)
        page.get_by_role("button", name="Editor", exact=True).click()
        page.get_by_role("button", name="Render lại cảnh này", exact=True).click()
        expect(page.locator("article.job").filter(has_text=project["title"]).first.locator(".job-status")).to_have_text(
            "completed", timeout=120000)
        page.get_by_role("button", name="Cấu hình", exact=True).click()
        expect(page.get_by_label("OpenAI API key", exact=False)).to_be_visible()
        page.screenshot(path=str(screenshots / "settings.png"), full_page=True)
        page.get_by_role("button", name="Tạo video", exact=True).click()
        page.get_by_role("combobox", name="AI Director", exact=True).select_option("manual")
        expect(page.get_by_role("textbox", name="Kịch bản nhập tay (mỗi dòng một cảnh, đọc nguyên văn)", exact=True)).to_be_visible()
        page.get_by_role("dialog").get_by_role("button", name="Đóng", exact=True).click()
        # Reopen a project after reload: persistence is server-side, not component state.
        page.reload()
        page.wait_for_load_state("networkidle")
        page.get_by_role("button", name="Dự án", exact=True).click()
        page.get_by_role("button", name=project["title"], exact=False).click()
        expect(page.get_by_label("Tên cảnh", exact=True)).to_have_value("Xin chào từ E2E")
        page.set_viewport_size({"width": 390, "height": 844})
        page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Unexpected horizontal overflow"
        assert not errors, errors
        browser.close()
    print(json.dumps({"e2e": "passed", "projectId": project["id"], "title": project["title"],
                      "screenshots": str(screenshots), "browserErrors": errors}, indent=2))


if __name__ == "__main__":
    main()
