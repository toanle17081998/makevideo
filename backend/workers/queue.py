import json
import threading
from copy import deepcopy

from backend.core.models import new_id
from backend.core.ownership import WorkspaceLock
from backend.core.storage import now
from backend.providers.speech import synthesize
from backend.services.lessons import execute_lesson_job, execute_show_job
from backend.services.media import aligned_duration, analyze_audio, caption_cues, frame_count
from backend.services.renderer import Cancelled, compose, render_scene


class JobQueue:
    def __init__(self, storage):
        self.storage = storage
        self.stop_event = threading.Event()
        self.wake = threading.Event()
        self.thread = None
        self.ownership = WorkspaceLock(storage.path(".worker.lock"))

    def start(self):
        if self.thread:
            raise RuntimeError("Worker already started")
        self.ownership.acquire()
        try:
            with self.storage.connect() as db:
                db.execute("UPDATE jobs SET status='interrupted',stage='Restart detected; retry to resume' "
                           "WHERE status='running'")
            self.thread = threading.Thread(target=self._run, name="mascot-worker", daemon=True)
            self.thread.start()
        except Exception:
            self.ownership.close()
            raise

    def close(self):
        self.stop_event.set()
        self.wake.set()
        if self.thread:
            self.thread.join(timeout=10)

    def create(self, project: dict, character: dict, scene_id=None) -> dict:
        project, character = deepcopy(project), deepcopy(character)
        fixture_assets = any(self.storage.get("assets", layer["assetId"]).get("source") == "original-test-artwork"
                             for layer in character["layers"])
        character["isDemo"] = character["isDemo"] or fixture_assets
        project["isDemo"] = project["isDemo"] or character["isDemo"]
        if not character["approved"]:
            raise ValueError("Review and approve the character rig before rendering")
        if scene_id and not any(s["id"] == scene_id for s in project["scenes"]):
            raise ValueError("Unknown scene")
        identifier = new_id()
        data = {"project": project, "character": character, "sceneId": scene_id}
        with self.storage.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            active = db.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('queued','running')").fetchone()[0]
            if active >= 10:
                raise ValueError("Queue limit reached (10 jobs)")
            db.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?)",
                       (identifier, project["id"], "queued", 0, "queued", None, json.dumps(data), now()))
        self.wake.set()
        return self.get(identifier)

    def create_lesson(self, lesson: dict, character: dict) -> dict:
        lesson, character = deepcopy(lesson), deepcopy(character)
        identifier = new_id()
        project_stub = {"id": f"lesson_{identifier[:10]}", "title": lesson["title"], "revision": 1}
        data = {"kind": "lesson", "lesson": lesson, "character": character, "project": project_stub, "sceneId": None}
        with self.storage.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            active = db.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('queued','running')").fetchone()[0]
            if active >= 10:
                raise ValueError("Hàng đợi đang đầy (tối đa 10 video cùng lúc)")
            db.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?)",
                       (identifier, project_stub["id"], "queued", 0, "Đang chờ tới lượt...", None, json.dumps(data), now()))
        self.wake.set()
        return self.get(identifier)

    def create_show(self, show: dict) -> dict:
        show = deepcopy(show)
        identifier = new_id()
        project_stub = {"id": f"lesson_show_{identifier[:8]}", "title": show["title"], "revision": 1}
        data = {"kind": "show", "show": show, "project": project_stub, "sceneId": None}
        with self.storage.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            active = db.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('queued','running')").fetchone()[0]
            if active >= 10:
                raise ValueError("Hàng đợi đang đầy (tối đa 10 video cùng lúc)")
            db.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?)",
                       (identifier, project_stub["id"], "queued", 0, "Đang chờ tới lượt...", None, json.dumps(data), now()))
        self.wake.set()
        return self.get(identifier)

    def get(self, identifier: str) -> dict:
        with self.storage.connect() as db:
            row = db.execute("SELECT * FROM jobs WHERE id=?", (identifier,)).fetchone()
        if not row:
            raise KeyError(identifier)
        result = dict(row)
        data = json.loads(result.pop("data"))
        result["output"] = data.get("output")
        result["sceneId"] = data.get("sceneId")
        result["projectTitle"] = data["project"]["title"]
        result["projectRevision"] = data["project"]["revision"]
        return result

    def list(self) -> list[dict]:
        with self.storage.connect() as db:
            rows = db.execute("SELECT id FROM jobs ORDER BY created_at DESC LIMIT 100").fetchall()
        return [self.get(row["id"]) for row in rows]

    def cancel(self, identifier: str) -> dict:
        self.get(identifier)
        self._update(identifier, expected=("queued", "running"), status="cancelled", stage="cancelled")
        return self.get(identifier)

    def retry(self, identifier: str) -> dict:
        with self.storage.connect() as db:
            row = db.execute("SELECT * FROM jobs WHERE id=?", (identifier,)).fetchone()
        if not row:
            raise KeyError(identifier)
        if row["status"] not in ("failed", "cancelled", "interrupted"):
            raise ValueError("Only failed/cancelled/interrupted jobs can be retried")
        data = json.loads(row["data"])
        if data.get("kind") == "show":
            return self.create_show(data["show"])
        if data.get("kind") == "lesson":
            return self.create_lesson(data["lesson"], data["character"])
        return self.create(data["project"], data["character"], data.get("sceneId"))

    def _update(self, identifier, expected=None, **fields):
        if not set(fields) <= {"status", "stage", "progress", "error", "data"}:
            raise ValueError("Unknown job field")
        with self.storage.connect() as db:
            condition = " AND status IN (" + ",".join("?" for _ in expected) + ")" if expected else ""
            cursor = db.execute("UPDATE jobs SET " + ",".join(f"{key}=?" for key in fields) + " WHERE id=?" + condition,
                                (*fields.values(), identifier, *(expected or ())))
            return cursor.rowcount

    def _loop(self):
        while not self.stop_event.is_set():
            with self.storage.connect() as db:
                db.execute("BEGIN IMMEDIATE")
                row = db.execute("SELECT * FROM jobs WHERE status='queued' ORDER BY created_at LIMIT 1").fetchone()
                if row:
                    db.execute("UPDATE jobs SET status='running',stage='starting' WHERE id=?", (row["id"],))
            if row:
                self._execute(dict(row))
            else:
                self.wake.wait(timeout=1)
                self.wake.clear()

    def _run(self):
        try:
            self._loop()
        finally:
            self.ownership.close()

    def _execute(self, row):
        identifier = row["id"]
        data = json.loads(row["data"])
        cancelled = lambda: self.stop_event.is_set() or self.get(identifier)["status"] == "cancelled"
        if data.get("kind") in ("lesson", "show"):
            try:
                def on_progress(val, stage_text):
                    self._update(identifier, expected=("running",), progress=min(0.98, max(0.0, float(val))), stage=stage_text)

                if data.get("kind") == "show":
                    output = execute_show_job(self.storage, identifier, deepcopy(data["show"]), on_progress, cancelled)
                else:
                    output = execute_lesson_job(self.storage, identifier, deepcopy(data["lesson"]), data["character"], on_progress, cancelled)
                if cancelled():
                    raise Cancelled()
                data["output"] = output
                self._update(identifier, expected=("running",), status="completed", progress=1, stage="Hoàn tất!", data=json.dumps(data))
            except Cancelled:
                status = "interrupted" if self.stop_event.is_set() else "cancelled"
                self._update(identifier, expected=("running",), status=status, stage=status)
            except Exception as exc:
                safe = str(exc)[:500] if isinstance(exc, (ValueError, RuntimeError, FileNotFoundError)) else type(exc).__name__
                self._update(identifier, expected=("running",), status="failed", stage="failed", error=safe)
            return

        project, character = deepcopy(data["project"]), data["character"]
        scenes = [s for s in project["scenes"] if not data["sceneId"] or s["id"] == data["sceneId"]]
        paths, aligned, audio_paths = [], [], {}
        try:
            effective_total = sum(s["duration"] for s in project["scenes"]
                                  if data["sceneId"] and s["id"] != data["sceneId"])
            for index, scene in enumerate(scenes):
                if cancelled():
                    raise Cancelled()
                self._update(identifier, expected=("running",), stage=f"voice {index + 1}/{len(scenes)}")
                audio = synthesize(self.storage, project, scene)
                speech_duration, envelope = analyze_audio(audio)
                scene.update(audioDuration=speech_duration, envelope=envelope,
                             duration=aligned_duration(scene["duration"], speech_duration, project["fps"]),
                             captions=caption_cues(scene["dialogue"], speech_duration))
                scene["frameCount"] = frame_count(scene["duration"], project["fps"])
                effective_total += scene["duration"]
                if scene["duration"] > 180 or effective_total > 600:
                    raise ValueError("Measured narration exceeds Lite limits (180s/scene, 600s/project). "
                                     "Shorten narration or split the project; audio was not truncated.")
                audio_paths[scene["id"]] = audio.relative_to(self.storage.root).as_posix()
            # Complete speech/timing preflight before any expensive animation encoding.
            for index, scene in enumerate(scenes):
                if cancelled():
                    raise Cancelled()
                audio = self.storage.path(audio_paths[scene["id"]])

                def progress(value, stage):
                    self._update(identifier, expected=("running",), progress=(index + value) / len(scenes) * 0.95,
                                 stage=f"scene {index + 1}/{len(scenes)} · {stage}")

                paths.append(render_scene(self.storage, project, scene, character, audio, progress, cancelled))
                aligned.append(scene)
            if cancelled():
                raise Cancelled()
            self._update(identifier, expected=("running",), stage="composition")
            output = compose(self.storage, paths, aligned, self.storage.path(f"renders/{identifier}"))
            output["audioPaths"] = audio_paths
            if cancelled():
                raise Cancelled()
            data["output"] = output
            self._update(identifier, expected=("running",), status="completed", progress=1, stage="completed", data=json.dumps(data))
        except Cancelled:
            status = "interrupted" if self.stop_event.is_set() else "cancelled"
            self._update(identifier, expected=("running",), status=status, stage=status)
        except Exception as exc:
            # Provider error strings may contain echoed request data. Do not persist raw SDK responses.
            safe = str(exc)[:500] if isinstance(exc, (ValueError, RuntimeError, FileNotFoundError)) else type(exc).__name__
            self._update(identifier, expected=("running",), status="failed", stage="failed", error=safe)
