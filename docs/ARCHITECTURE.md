# Architecture

## Modular monolith
React/Vite UI → versioned localhost FastAPI → application services → SQLite + workspace.
One persistent SQLite worker executes planning, speech, timing, per-scene render and composition. SQLite is the source of truth; cache files are derived.

## Rendering decision
A small shared, deterministic Canvas2D module supplies both React preview and headless Chromium frames. Python Playwright drives that same module. FFmpeg encodes and composes. This keeps the Lite baseline independent of video models and avoids implementing two conflicting animation engines.

Remotion/Motion Canvas remain future candidates/adapters, not bundled dependencies. The direct repository research supports this choice; see `REPOSITORY_RESEARCH.md` and `adr/001-cpu-shared-canvas-renderer.md`.

## Boundaries
- `backend/core`: validated project/rig schemas, safe paths and persistence.
- `backend/providers`: typed AI/TTS adapters, explicit network permission and OS-keyring secrets.
- `backend/services`: import, audio analysis, structured planning, rendering.
- `backend/workers`: durable queue, stage/progress/cancellation and recovery.
- `packages/animation-engine`: pure time sampling + Canvas rendering.
- `apps/web`: project creation, scene editing, calibration, preview, settings and jobs.
- `apps/desktop`: isolated Electron shell; no Node integration in page.

## Timing contract
Scene time is seconds, transforms use normalized coordinates. Renderer samples absolute time, never accumulated deltas. PCM audio is measured by FFprobe; scene length is at least narration length plus a short tail. Energy cues end at the real audio boundary. Frames = ceil(duration × fps); audio is padded to that exact frame-aligned duration. Captions use scene offsets. Scene transitions are in-scene fades (no hidden overlaps).

## Trust boundary
No browser receives stored keys. Backend listens on loopback. Non-loopback endpoints are refused for local-only adapters. Uploads are decoded, bounded, re-encoded and assigned generated names; original bytes retained but never rendered as active content. Source paths are resolved under a workspace root. CLI arguments are lists, never shell strings. Imported/AI JSON passes Pydantic validation and an action allowlist. CORS and Origin checks restrict browser writes.

## Recovery and edits
Project revision and historical snapshots use SQLite transactions. A worker operates on a project snapshot. Updating a scene does not mutate an in-flight job. Cache keys include scene, character, referenced image hashes, voice settings, renderer version and output settings. Restart marks interrupted jobs recoverable; retry reuses finished scenes.

Recovery starts only after acquiring a workspace-wide OS file lock. Desktop reuses a backend only when both repository and intended workspace match, and only terminates a backend it started itself.
