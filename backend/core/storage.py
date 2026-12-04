import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def digest(value) -> str:
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Storage:
    def __init__(self, root: Path | None = None):
        self.root = (root or Path(os.environ.get("MASCOT_WORKSPACE", ROOT / "workspace"))).resolve()
        for name in ("assets", "originals", "cache/audio", "cache/scenes", "renders", "temp"):
            (self.root / name).mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY, data TEXT NOT NULL, revision INTEGER NOT NULL, updated_at TEXT);
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY, project_id TEXT, data TEXT, created_at TEXT);
                CREATE TABLE IF NOT EXISTS characters (id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS assets (id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS settings (id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY, project_id TEXT, status TEXT, progress REAL,
                    stage TEXT, error TEXT, data TEXT, created_at TEXT);
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.root / "studio.sqlite", timeout=15)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def path(self, relative: str) -> Path:
        path = (self.root / relative).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("Path outside workspace")
        return path

    def put(self, table: str, identifier: str, data: dict):
        if table not in ("assets", "characters", "settings"):
            raise ValueError("Unknown collection")
        with self.connect() as db:
            db.execute(f"INSERT OR REPLACE INTO {table}(id,data) VALUES (?,?)",
                       (identifier, json.dumps(data, ensure_ascii=False)))

    def get(self, table: str, identifier: str) -> dict:
        if table not in ("assets", "characters", "settings", "projects"):
            raise ValueError("Unknown collection")
        with self.connect() as db:
            row = db.execute(f"SELECT data FROM {table} WHERE id=?", (identifier,)).fetchone()
        if not row:
            raise KeyError(identifier)
        return json.loads(row["data"])

    def list(self, table: str) -> list[dict]:
        if table not in ("assets", "characters", "projects"):
            raise ValueError("Unknown collection")
        with self.connect() as db:
            rows = db.execute(f"SELECT data FROM {table} ORDER BY rowid DESC LIMIT 200").fetchall()
        return [json.loads(row["data"]) for row in rows]

    def save_project(self, project, create=False):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM projects WHERE id=?", (project.id,)).fetchone()
            if row and (create or project.revision != row["revision"]):
                raise ValueError("Revision conflict: reload project before saving")
            if not row and not create:
                raise KeyError(project.id)
            if row:
                db.execute("INSERT INTO history(project_id,data,created_at) VALUES(?,?,?)",
                           (project.id, row["data"], now()))
            project = project.model_copy(update={"revision": (row["revision"] + 1) if row else 1})
            db.execute("INSERT OR REPLACE INTO projects VALUES (?,?,?,?)",
                       (project.id, project.model_dump_json(), project.revision, now()))
        return project

    def undo(self, identifier: str):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM history WHERE project_id=? ORDER BY id DESC LIMIT 1",
                             (identifier,)).fetchone()
            current = db.execute("SELECT revision FROM projects WHERE id=?", (identifier,)).fetchone()
            if not row or not current:
                raise ValueError("No undo history")
            data = json.loads(row["data"])
            data["revision"] = current["revision"] + 1
            db.execute("UPDATE projects SET data=?,revision=?,updated_at=? WHERE id=?",
                       (json.dumps(data, ensure_ascii=False), data["revision"], now(), identifier))
            db.execute("DELETE FROM history WHERE id=?", (row["id"],))
        return data
