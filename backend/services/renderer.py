import base64
import hashlib
import json
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

from backend.core.storage import ROOT, digest
from backend.services.media import binary, frame_count, probe, run_media, subtitle_files

ENGINE = ROOT / "packages/animation-engine/renderer.js"


class Cancelled(Exception):
    pass


def character_images(storage, character: dict) -> dict:
    images = {}
    for layer in character["layers"]:
        asset = storage.get("assets", layer["assetId"])
        data = storage.path(asset["path"]).read_bytes()
        images[layer["assetId"]] = "data:image/png;base64," + base64.b64encode(data).decode()
    return images


def cache_key(storage, project: dict, scene: dict, character: dict, audio_path: Path | None = None) -> str:
    hashes = [storage.get("assets", layer["assetId"])["contentHash"] for layer in character["layers"]]
    audio_hash = None
    if audio_path:
        with audio_path.open("rb") as stream:
            audio_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    return digest(dict(scene=scene, character=character, images=hashes,
                       width=project["width"], height=project["height"], fps=project["fps"],
                       isDemo=project["isDemo"], voice=project["voice"], language=project["language"],
                       audioHash=audio_hash,
                       renderer=digest(ENGINE.read_text(encoding="utf-8"))))


def render_scene(storage, project, scene, character, audio_path, progress, cancelled):
    key = cache_key(storage, project, scene, character, audio_path)
    destination = storage.path(f"cache/scenes/{key}.mp4")
    if destination.exists():
        try:
            metadata = probe(destination)
            if len(metadata["streams"]) >= 2:
                progress(1, "cached")
                return destination
        except (RuntimeError, KeyError):
            pass
    temporary = destination.with_suffix(".partial.mp4")
    log_path = destination.with_suffix(".log")
    frames = scene.get("frameCount") or frame_count(scene["duration"], project["fps"])
    arguments = [binary("ffmpeg"), "-y", "-v", "error", "-f", "image2pipe", "-vcodec", "png",
                 "-framerate", str(project["fps"]), "-i", "pipe:0", "-i", str(audio_path),
                 "-map", "0:v:0", "-map", "1:a:0", "-af", "apad", "-t", str(frames / project["fps"]),
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                 "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-movflags", "+faststart", str(temporary)]
    with log_path.open("wb") as log, sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        process = subprocess.Popen(arguments, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log)
        try:
            page = browser.new_page(viewport={"width": project["width"], "height": project["height"]})
            page.set_content(f'<canvas id="frame" width="{project["width"]}" height="{project["height"]}"></canvas>')
            page.add_script_tag(content=ENGINE.read_text(encoding="utf-8").replace("export ", ""))
            render_character = dict(character, isDemo=character["isDemo"] or project["isDemo"])
            page.evaluate("""async ({scene,character,sources}) => {
                window.scene=scene; window.character=character; window.images={};
                for (const [id,src] of Object.entries(sources)) {
                    const image=new Image(); image.src=src; await image.decode(); window.images[id]=image;
                }
            }""", dict(scene=scene, character=render_character, sources=character_images(storage, character)))
            for frame in range(frames):
                if cancelled():
                    raise Cancelled("Render cancelled")
                png = page.evaluate("""t => {
                    drawFrame(document.getElementById('frame'),window.scene,window.character,t,window.images);
                    return document.getElementById('frame').toDataURL('image/png').split(',')[1];
                }""", frame / project["fps"])
                process.stdin.write(base64.b64decode(png))
                if frame % max(1, project["fps"] // 2) == 0:
                    progress(frame / frames, "frames")
            process.stdin.close()
            if process.wait(timeout=120):
                raise RuntimeError(log_path.read_text(errors="replace")[-1600:])
        except Exception:
            process.kill()
            process.wait(timeout=10)
            temporary.unlink(missing_ok=True)
            raise
        finally:
            browser.close()
    probe(temporary)
    temporary.replace(destination)
    progress(1, "encoded")
    return destination


def compose(storage, scene_paths: list[Path], scenes: list[dict], output_folder: Path) -> dict:
    output_folder.mkdir(parents=True, exist_ok=True)
    # Paths originate exclusively from SHA-256 cache filenames. Escape the workspace prefix too.
    listing = output_folder / "concat.txt"
    listing.write_text("\n".join("file '" + str(path).replace("\\", "/").replace("'", "'\\''") + "'"
                                 for path in scene_paths), encoding="utf-8")
    video = output_folder / "video.mp4"
    total = sum(scene["duration"] for scene in scenes)
    run_media([binary("ffmpeg"), "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
               "-vf", "setpts=PTS-STARTPTS", "-af", "aresample=async=1:first_pts=0,asetpts=PTS-STARTPTS",
               "-t", str(total), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
               "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(video)])
    audio = output_folder / "audio.wav"
    run_media([binary("ffmpeg"), "-y", "-v", "error", "-i", str(video), "-vn",
               "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", str(audio)])
    subtitle_files(scenes, output_folder)
    metadata = probe(video)
    (output_folder / "ffprobe.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (output_folder / "aligned-scenes.json").write_text(json.dumps(scenes, ensure_ascii=False, indent=2),
                                                      encoding="utf-8")
    return {"video": video.relative_to(storage.root).as_posix(),
            "audio": audio.relative_to(storage.root).as_posix(),
            "srt": (output_folder / "subtitles.srt").relative_to(storage.root).as_posix(),
            "vtt": (output_folder / "subtitles.vtt").relative_to(storage.root).as_posix(),
            "scenes": scenes, "metadata": metadata}
