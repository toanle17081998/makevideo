import io
import threading
from copy import deepcopy
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import pytest
from PIL import Image
from playwright.sync_api import sync_playwright

from backend.core.models import ShowBuildRequest
from backend.core.storage import Storage
from backend.services import lessons
from backend.services.backgrounds import import_background, resolve_backgrounds
from backend.services.media import binary, probe, run_media, silent_audio
from pipeline.show_composer import build_interactive_show


def png(color):
    stream = io.BytesIO()
    Image.new("RGB", (180, 320), color).save(stream, "PNG")
    return stream.getvalue()


def test_preview_export_share_scene_images_and_preserve_snapshots(tmp_path, monkeypatch):
    store = Storage(tmp_path)
    a = import_background(store, png("red"), "OFFLINE_TEST_red.png")
    b = import_background(store, png("blue"), "OFFLINE_TEST_blue.png")
    show = ShowBuildRequest(
        title="OFFLINE BACKGROUND TEST · silent audio · not approved reference",
        cast=[{"id": "lan", "name": "Test actor", "rolePreset": "female_teacher"}],
        viProvider="silent", deProvider="silent", autoBgm=False, enableSfx=False,
        backgrounds=[
            {"id": "airport", "name": "Sân bay", "mode": "image", "assetId": a["id"]},
            {"id": "train", "name": "Tàu", "mode": "image", "assetId": b["id"]},
        ],
        turns=[
            {"speakerId": "lan", "text": "Một", "backgroundId": "airport", "boardDe": "A"},
            {"speakerId": "lan", "text": "Hai", "backgroundId": "train"},
            {"speakerId": "lan", "text": "Ba"},
        ],
    ).model_dump()
    original, captured = deepcopy(show), []

    class StageReady(Exception):
        pass

    def stage(**kwargs):
        captured.append(kwargs)
        raise StageReady()

    def sfx(path):
        path.write_bytes(silent_audio(0.05))
        return path

    monkeypatch.setattr(lessons, "_resolve_actor_spec", lambda actor: actor)
    monkeypatch.setattr(lessons, "build_interactive_show", stage)
    for name in ("make_pop_sfx", "make_chime_sfx", "make_whoosh_sfx", "make_tada_sfx"):
        monkeypatch.setattr(lessons, name, sfx)
    with pytest.raises(StageReady):
        lessons.prepare_show_preview(store, show)
    with pytest.raises(StageReady):
        lessons.execute_show_job(store, "background-test", show, lambda *_: None, lambda: False)
    assert captured[0]["backgrounds"] == captured[1]["backgrounds"] == resolve_backgrounds(store, show)
    for value in captured:
        assert [turn["backgroundId"] for turn in value["turns"]] == ["airport", "train", "train"]
        assert value["turns"][1]["boardDe"] == ""
    assert show == original
    modified = deepcopy(show)
    modified["backgrounds"][0]["assetId"] = b["id"]
    assert lessons._plan_show_audio(show, store.path("cache/audio"))[0] == lessons._plan_show_audio(modified, store.path("cache/audio"))[0]


@pytest.mark.render
def test_shared_canvas_scene_switch_and_real_mp4(tmp_path):
    pose = tmp_path / "OFFLINE_TEST_pose.png"
    red, blue = tmp_path / "OFFLINE_TEST_red.png", tmp_path / "OFFLINE_TEST_blue.png"
    pose.write_bytes(png("white"))
    red.write_bytes(png("red"))
    blue.write_bytes(png("blue"))
    audio = tmp_path / "OFFLINE_TEST_silence.wav"
    audio.write_bytes(silent_audio(0.75))
    project = tmp_path / "project"
    build_interactive_show(
        project_dir=project,
        cast=[{"id": "test", "name": "OFFLINE TEST </script><script>window.__unexpected=true</script>",
               "slot": "center", "showMouth": False, "poses": {"normal": str(pose)}}],
        turns=[
            {"id": f"t{i}", "speakerId": "test", "lang": "vi", "text": "OFFLINE TEST · silent audio",
             "start": i * 0.75, "duration": 0.75, "wavPath": str(audio), "energy": [0],
             "backgroundId": background}
            for i, background in enumerate(["airport", "train"])
        ],
        backgrounds=[{"id": "airport", "imagePath": str(red)}, {"id": "train", "imagePath": str(blue)}],
        sfx_events=[], width=360, height=640, fps=4,
        title="OFFLINE BACKGROUND TEST · NOT APPROVED ART",
    )
    html = (project / "index.html").read_text(encoding="utf-8")
    assert 'src="renderer.js"' in html
    assert 'src="gsap.min.js"' in html
    assert "https://" not in html
    assert "</script><script>window.__unexpected" not in html
    errors, network = [], []
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(project)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={"width": 360, "height": 640})
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("request", lambda request: network.append(request.url) if request.url.startswith("http") and not request.url.startswith(base + "/") else None)
                page.goto(base)
                # GSAP timelines are thenables; waiting on the object itself never resolves while paused.
                page.wait_for_function("Boolean(window.__timelines?.['euno-show'])")
                assert page.evaluate("window.__unexpected === undefined")

                def pixel(time):
                    return page.evaluate("""t => {
                      window.__timelines['euno-show'].time(t);
                      return Array.from(document.getElementById('background-canvas').getContext('2d').getImageData(0,0,1,1).data);
                    }""", time)

                assert pixel(0.2) == [255, 0, 0, 255]
                assert pixel(1.0) == [0, 0, 255, 255]
                assert pixel(0.2) == [255, 0, 0, 255]
                for index in range(6):
                    pixel(index / 4 + 0.01)
                    page.screenshot(path=str(tmp_path / f"frame_{index:03d}.png"))
                assert not errors, errors
                assert not network, network
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
    combined_audio = tmp_path / "OFFLINE_TEST_full_silence.wav"
    combined_audio.write_bytes(silent_audio(1.5))
    video = tmp_path / "OFFLINE_TEST_backgrounds.mp4"
    run_media([binary("ffmpeg"), "-y", "-v", "error", "-framerate", "4",
               "-i", str(tmp_path / "frame_%03d.png"), "-i", str(combined_audio),
               "-t", "1.5", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(video)])
    streams = probe(video)["streams"]
    assert next(s for s in streams if s["codec_type"] == "video")["nb_frames"] == "6"
    run_media([binary("ffmpeg"), "-v", "error", "-i", str(video), "-f", "null", "-"])
