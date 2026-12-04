import io
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from backend.core.models import (
    Character, LessonBuildRequest, PlanRequest, Project, RenderRequest,
    ScriptParseRequest, Settings, SettingsUpdate, ShowBuildRequest,
    BackgroundGenerationRequest, ImageModelRequest,
)
from backend.core.storage import ROOT, Storage
from backend.providers.configuration import local_endpoint, public_settings, save_secret, secret, settings as read_config
from backend.providers.director import create_plan
from backend.services.assets import MAX_UPLOAD, import_image, store_bytes
from backend.services.backgrounds import (
    ImageProviderError, discover_image_models, generate_background, import_background, resolve_backgrounds,
)
from backend.services.fixtures import create_fixture
from backend.services.lessons import (
    list_mascot_pack, prepare_show_preview, resolve_mascot_pack_file, tts_readiness,
)
from backend.services.script_parser import analyze_user_script, generate_ai_show_script
from backend.services.media import normalize_audio, probe
from backend.services.system import system_report
from backend.workers.queue import JobQueue

ORIGINS = {"http://127.0.0.1:5173", "http://localhost:5173",
           "http://127.0.0.1:8765", "http://localhost:8765"}
PREFIX = "/api/v1"


def create_app(storage: Storage | None = None, start_worker=True):
    store = storage or Storage()
    queue = JobQueue(store)
    machine = None

    @asynccontextmanager
    async def lifespan(app):
        nonlocal machine
        machine = system_report(store)
        if start_worker:
            queue.start()
        yield
        queue.close()

    app = FastAPI(title="Mascot AI Studio", version="0.1.0", lifespan=lifespan)
    app.state.storage, app.state.queue = store, queue
    app.add_middleware(CORSMiddleware, allow_origins=sorted(ORIGINS),
                       allow_methods=["GET", "POST", "PUT"], allow_headers=["Content-Type"])

    @app.middleware("http")
    async def local_security(request: Request, call_next):
        if request.url.hostname not in ("127.0.0.1", "localhost", "::1", "testserver"):
            return JSONResponse({"detail": "Loopback host required"}, status_code=403)
        origin = request.headers.get("origin")
        if origin and origin not in ORIGINS:
            return JSONResponse({"detail": "Origin not allowed"}, status_code=403)
        length = request.headers.get("content-length")
        if length and (not length.isdigit() or int(length) > MAX_UPLOAD + 1024 * 1024):
            return JSONResponse({"detail": "Request exceeds 21 MB"}, status_code=413)
        if request.headers.get("transfer-encoding"):
            return JSONResponse({"detail": "Use a bounded Content-Length request"}, status_code=411)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.exception_handler(KeyError)
    async def not_found(request, exc):
        return JSONResponse({"detail": "Resource not found"}, status_code=404)

    @app.exception_handler(ValueError)
    async def invalid(request, exc):
        return JSONResponse({"detail": str(exc)[:600]}, status_code=422)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        errors = [{"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
                  for error in exc.errors()]
        return JSONResponse({"detail": errors}, status_code=422)

    @app.get(PREFIX + "/system")
    def system():
        return machine or system_report(store)

    @app.get(PREFIX + "/tts-status")
    def read_tts_status():
        return tts_readiness()

    @app.get(PREFIX + "/mascot-pack")
    def mascot_pack():
        return list_mascot_pack()

    @app.get(PREFIX + "/mascot-pack/files/{filename}")
    def mascot_pack_file(filename: str):
        return FileResponse(resolve_mascot_pack_file(filename))

    @app.post(PREFIX + "/mascot-pack/import", status_code=201)
    def import_from_mascot_pack(body: dict):
        filename = str(body.get("filename", ""))
        path = resolve_mascot_pack_file(filename)
        char = import_image(store, path.read_bytes(), path.name, body.get("name") or path.stem)
        char.approved = True
        store.put("characters", char.id, char.model_dump())
        return char

    @app.get(PREFIX + "/settings")
    def read_settings():
        return public_settings(store)

    @app.put(PREFIX + "/settings")
    def update_settings(body: SettingsUpdate):
        local_endpoint(body.ollamaEndpoint)
        local_endpoint(body.comfyEndpoint)
        for provider, value in (("openai", body.openaiKey), ("gemini", body.geminiKey)):
            if value is not None:
                save_secret(provider, value)
        config = Settings.model_validate(body.model_dump(exclude={"openaiKey", "geminiKey"}))
        store.put("settings", "application", config.model_dump())
        return public_settings(store)

    @app.post(PREFIX + "/fixtures", status_code=201)
    def fixtures():
        return create_fixture(store)

    @app.get(PREFIX + "/characters")
    def characters():
        return store.list("characters")

    @app.post(PREFIX + "/characters", status_code=201)
    async def upload_character(file: UploadFile = File(...), name: str = Form("Mascot")):
        data = await file.read(MAX_UPLOAD + 1)
        return import_image(store, data, file.filename or "image", name)

    @app.put(PREFIX + "/characters/{identifier}")
    def update_character(identifier: str, body: Character):
        original = store.get("characters", identifier)
        if identifier != body.id:
            raise ValueError("Character ID mismatch")
        for layer in body.layers:
            asset = store.get("assets", layer.assetId)
            if asset.get("mime") != "image/png":
                raise ValueError("Layer must reference a sanitized raster image")
            if asset.get("source") == "original-test-artwork":
                body.isDemo = True
        body.isDemo = body.isDemo or original["isDemo"]
        store.put("characters", identifier, body.model_dump())
        return body

    @app.get(PREFIX + "/assets")
    def assets():
        return store.list("assets")

    @app.post(PREFIX + "/backgrounds", status_code=201)
    async def upload_background(file: UploadFile = File(...)):
        return import_background(store, await file.read(MAX_UPLOAD + 1), file.filename or "background.png")

    @app.post(PREFIX + "/backgrounds/models")
    def image_models(body: ImageModelRequest):
        try:
            return discover_image_models(store, body.allowExternal)
        except ImageProviderError as exc:
            raise HTTPException(502, str(exc)) from exc

    @app.post(PREFIX + "/backgrounds/generations", status_code=201)
    def image_generation(body: BackgroundGenerationRequest):
        try:
            return generate_background(store, body)
        except ImageProviderError as exc:
            raise HTTPException(502, str(exc)) from exc

    @app.post(PREFIX + "/audio", status_code=201)
    async def import_audio(file: UploadFile = File(...)):
        data = await file.read(MAX_UPLOAD + 1)
        if not data or len(data) > MAX_UPLOAD:
            raise ValueError("Audio upload limit: 20 MB")
        # Accept WAV only, with a bounded decoded duration. No arbitrary media URL/protocol handling.
        import wave
        try:
            with wave.open(io.BytesIO(data)) as wav:
                if wav.getnframes() / wav.getframerate() > 180:
                    raise ValueError("Audio limit: 180 seconds per scene")
        except (wave.Error, EOFError) as exc:
            raise ValueError("Import PCM WAV audio only") from exc
        from backend.core.models import new_id
        raw, normalized = store.path(f"temp/{new_id()}.wav"), store.path(f"temp/{new_id()}.wav")
        try:
            raw.write_bytes(data)
            normalize_audio(raw, normalized)
            return store_bytes(store, normalized.read_bytes(), "wav", {
                "source": "upload", "mime": "audio/wav", "license": "User-provided",
                "duration": float(probe(normalized)["format"]["duration"]),
            })
        finally:
            raw.unlink(missing_ok=True)
            normalized.unlink(missing_ok=True)

    @app.post(PREFIX + "/bgm", status_code=201)
    async def import_bgm(file: UploadFile = File(...)):
        data = await file.read(MAX_UPLOAD + 1)
        if not data or len(data) > MAX_UPLOAD:
            raise ValueError("File nhạc nền tối đa 20 MB")
        ext = "." + (file.filename or "bgm.mp3").rsplit(".", 1)[-1].lower()
        if ext not in (".mp3", ".wav", ".m4a", ".ogg"):
            raise ValueError("Chỉ hỗ trợ nhạc nền MP3, WAV, M4A hoặc OGG")
        from backend.core.models import new_id
        raw, normalized = store.path(f"temp/{new_id()}{ext}"), store.path(f"temp/{new_id()}.wav")
        try:
            raw.write_bytes(data)
            normalize_audio(raw, normalized)
            dur = float(probe(normalized)["format"]["duration"])
            if dur > 600:
                raise ValueError("Nhạc nền tối đa 10 phút")
            return store_bytes(store, normalized.read_bytes(), "wav", {
                "source": "bgm-upload", "mime": "audio/wav", "license": "User-provided",
                "duration": dur, "name": (file.filename or "Nhạc nền")[:120],
            })
        finally:
            raw.unlink(missing_ok=True)
            normalized.unlink(missing_ok=True)

    @app.post(PREFIX + "/lessons/jobs", status_code=201)
    def create_lesson_job(body: LessonBuildRequest):
        if body.characterId:
            character = store.get("characters", body.characterId)
        else:
            resolve_mascot_pack_file(body.mascotFile or "")
            character = {"id": "pack", "name": body.mascotFile, "approved": True, "isDemo": False, "layers": []}
        for card in body.cards:
            if card.mascotFile:
                resolve_mascot_pack_file(card.mascotFile)
        if body.bgmAssetId:
            bgm = store.get("assets", body.bgmAssetId)
            if bgm.get("mime") != "audio/wav":
                raise ValueError("File nhạc nền không hợp lệ")
        return queue.create_lesson(body.model_dump(), character)

    @app.post(PREFIX + "/shows/jobs", status_code=201)
    def create_show_job(body: ShowBuildRequest):
        resolve_backgrounds(store, body.model_dump())
        for actor in body.cast:
            if actor.rolePreset == "custom" or actor.mascotFile:
                resolve_mascot_pack_file(actor.mascotFile or "")
        if body.bgmAssetId:
            bgm = store.get("assets", body.bgmAssetId)
            if bgm.get("mime") != "audio/wav":
                raise ValueError("File nhạc nền không hợp lệ")
        return queue.create_show(body.model_dump())

    @app.post(PREFIX + "/shows/parse")
    def parse_show_script(body: ScriptParseRequest):
        if body.mode == "ai":
            if not body.allowExternal:
                raise ValueError("Cần bật quyền cho phép gửi nội dung tới AI trước khi dùng AI Đạo Diễn.")
            cfg = read_config(store)
            result = generate_ai_show_script(
                raw_text=body.rawText,
                base_url=cfg.openaiBaseUrl,
                model=cfg.openaiModel,
                api_key=secret("openai"),
            )
        else:
            result = analyze_user_script(body.rawText)
        installed = tts_readiness()["rolePiperVoices"]
        for actor in result["cast"]:
            recommended = installed.get(actor.get("rolePreset"))
            if recommended and not actor.get("deVoice"):
                actor["deVoice"] = recommended
                actor["deTimbre"] = "natural"
        return result

    @app.post(PREFIX + "/shows/preview")
    def preview_show(body: ShowBuildRequest):
        resolve_backgrounds(store, body.model_dump())
        for actor in body.cast:
            if actor.rolePreset == "custom" or actor.mascotFile:
                resolve_mascot_pack_file(actor.mascotFile or "")
        if body.bgmAssetId:
            bgm = store.get("assets", body.bgmAssetId)
            if bgm.get("mime") != "audio/wav":
                raise ValueError("File nhạc nền không hợp lệ")
        return prepare_show_preview(store, body.model_dump())

    @app.get(PREFIX + "/previews/{preview_id}/{rel_path:path}")
    def serve_preview_asset(preview_id: str, rel_path: str):
        if not preview_id.isalnum() or len(preview_id) > 64:
            raise HTTPException(404, "Preview not found")
        base_dir = store.path(f"previews/{preview_id}")
        target = store.path(f"previews/{preview_id}/{rel_path}")
        if not target.is_relative_to(base_dir.resolve()) or not target.is_file():
            raise HTTPException(404, "Preview file not found")
        if target.suffix.lower() not in (".html", ".png", ".jpg", ".jpeg", ".webp", ".wav", ".json", ".js"):
            raise HTTPException(404, "Unsupported preview file")
        return FileResponse(target)

    @app.post(PREFIX + "/plans", status_code=201)
    def plans(body: PlanRequest):
        try:
            return create_plan(store, body)
        except (ValueError, KeyError):
            raise
        except Exception as exc:
            raise HTTPException(502, f"Provider request failed ({type(exc).__name__}); no demo fallback") from exc

    @app.get(PREFIX + "/projects")
    def projects():
        return store.list("projects")

    @app.post(PREFIX + "/projects", status_code=201)
    def create_project(body: Project):
        character = store.get("characters", body.characterId)
        body.isDemo = body.isDemo or character["isDemo"] or body.voice.provider == "demo"
        return store.save_project(body, create=True)

    @app.get(PREFIX + "/projects/{identifier}")
    def project(identifier: str):
        return store.get("projects", identifier)

    @app.put(PREFIX + "/projects/{identifier}")
    def save_project(identifier: str, body: Project):
        if identifier != body.id:
            raise ValueError("Project ID mismatch")
        character = store.get("characters", body.characterId)
        previous = store.get("projects", identifier)
        body.isDemo = body.isDemo or previous["isDemo"] or character["isDemo"] or body.voice.provider == "demo"
        try:
            return store.save_project(body)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post(PREFIX + "/projects/{identifier}/undo")
    def undo(identifier: str):
        return store.undo(identifier)

    @app.post(PREFIX + "/projects/{identifier}/jobs", status_code=201)
    def render(identifier: str, body: RenderRequest):
        project = store.get("projects", identifier)
        character = store.get("characters", project["characterId"])
        return queue.create(project, character, body.sceneId)

    @app.get(PREFIX + "/jobs")
    def jobs():
        return queue.list()

    @app.get(PREFIX + "/jobs/{identifier}")
    def job(identifier: str):
        return queue.get(identifier)

    @app.post(PREFIX + "/jobs/{identifier}/cancel")
    def cancel(identifier: str):
        return queue.cancel(identifier)

    @app.post(PREFIX + "/jobs/{identifier}/retry", status_code=201)
    def retry(identifier: str):
        return queue.retry(identifier)

    @app.get(PREFIX + "/files/{relative:path}")
    def media(relative: str):
        path = store.path(relative)
        if not path.is_file() or path.suffix.lower() not in (".png", ".mp4", ".wav", ".srt", ".vtt", ".ass"):
            raise HTTPException(404, "Media not found")
        return FileResponse(path)

    @app.get("/{path:path}")
    def web(path: str):
        dist = ROOT / "apps/web/dist"
        target = (dist / path).resolve()
        if path.startswith(("api/", "docs/", "openapi")):
            raise HTTPException(404)
        if not target.is_relative_to(dist.resolve()):
            raise HTTPException(404)
        if target.is_file():
            return FileResponse(target)
        if (dist / "index.html").exists():
            return FileResponse(dist / "index.html")
        return JSONResponse({"application": "Mascot AI Studio", "message": "Run npm run build or npm run dev",
                             "docs": "/docs"})

    return app
