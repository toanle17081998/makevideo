# Technology stack

| Boundary | Choice | Reason |
|---|---|---|
| UI | React + TypeScript + Vite | Small local development/build loop |
| API | Python FastAPI + Pydantic | Validation/OpenAPI, existing local environment |
| Persistence | SQLite + files | Transactional jobs/projects without services |
| Animation | Shared Canvas2D JavaScript | Identity-preserving deterministic frames, no GPU required |
| Frame worker | Python Playwright/Chromium | Exact same drawing code as browser preview |
| Media | System FFmpeg + FFprobe | Real H.264/AAC MP4 and objective validation |
| Speech | Provider adapters + imported WAV | No mandatory cloud subscription |
| Secrets | OS credential store via keyring | Never returned to renderer process |
| Desktop | Electron | Isolated local shell; installer deferred |
| Tests | Pytest + Vitest + Playwright | Unit/API/media and browser boundaries |

Avoid state/query/UI frameworks until a working vertical slice needs them. No reason to add all preferred libraries merely for a dependency checklist. ComfyUI, Piper, Rhubarb, PixiJS, Remotion and Motion Canvas are optional future integrations subject to research.
