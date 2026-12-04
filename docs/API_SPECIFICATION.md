# API

Base: `http://127.0.0.1:8765/api/v1`. Runtime OpenAPI: `/docs` and `/openapi.json`.

Planned Lite endpoints:
- `GET /system` — machine/dependency report, no credentials.
- `GET/PUT /settings` — non-secret config plus write-only optional API key fields; responses only report key presence.
- `GET/POST /characters` — list and image import.
- `PUT /characters/{id}` — validated character/rig.
- `POST /fixtures` — explicitly labelled offline fixture bootstrap.
- `GET/POST /projects` — list/create.
- `GET/PUT /projects/{id}` — read/save with revision conflict checks.
- `POST /projects/{id}/undo` — previous snapshot.
- `POST /plans` — explicit production or demo plan provider.
- `POST /projects/{id}/jobs` — immutable render snapshot; optional scene ID.
- `GET /jobs`, `GET /jobs/{id}` — persistent progress/status.
- `POST /jobs/{id}/cancel`, `POST /jobs/{id}/retry`.
- `POST /audio` — import narration.
- `GET /files/{path}` — root-contained non-active media only.

All unknown model fields rejected. Validation errors return 422; missing resources 404; revision conflict 409. External calls require `allowExternal=true`. See runtime OpenAPI for exact implemented request bodies; do not rely on this planning outline as a generated client.

All endpoints listed above are implemented. `/plans` accepts `manual`, `demo`, `openai`, `gemini`, `ollama`; manual/demo are explicitly non-AI modes. JSON schemas are exported under `packages/project-schema/`. `GET /assets` lists sanitized media metadata. Job output includes aligned scenes, measured energy/captions, per-scene audio paths and FFprobe metadata. Progress uses bounded client polling in this delivery (no SSE/WebSocket claim).
