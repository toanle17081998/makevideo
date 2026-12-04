# SQLite schema and filesystem

SQLite uses WAL and short-lived connections. JSON payloads are validated application objects.

- `projects(id TEXT PRIMARY KEY, data TEXT, revision INTEGER, updated_at TEXT)`.
- `history(id INTEGER PRIMARY KEY, project_id TEXT, data TEXT, created_at TEXT)`: previous snapshots for undo; no automatic history pruning yet.
- `characters(id TEXT PRIMARY KEY, data TEXT)`: approved rig/profile and imported originals metadata.
- `assets(id TEXT PRIMARY KEY, data TEXT)`: generated IDs, MIME, SHA-256, normalized path, provenance/license, original path.
- `jobs(id TEXT PRIMARY KEY, project_id TEXT, status TEXT, progress REAL, stage TEXT, error TEXT, data TEXT, created_at TEXT)`: immutable input snapshot and derived output paths. States queued/running/completed/failed/cancelled/interrupted.
- `settings(key TEXT PRIMARY KEY, data TEXT)`: non-secret configuration only.

Workspace contains `originals/`, `assets/`, `cache/audio/`, `cache/scenes/`, `renders/`, `temp/`. Secrets live in the OS keychain or process environment, never in SQLite. Workspace path checks reject traversal and symlinks escaping root.
