# Implementation status — 2026-12-01

## Outcome

**A working Lite vertical slice is implemented and locally verified. The requested complete EAUT MVP acceptance gate is NOT passed.**

Source, desktop-style web editor, Electron shell and a real 30-second MP4 exist. This is not a UI-only prototype. AI/Vietnamese production acceptance remains blocked by missing approved inputs/provider configuration; phases 2–5 are only partially addressed.

## Implemented

| Area | Actual capability |
|---|---|
| Research | All 17 requested repositories directly inspected; pinned source/license/manifests and evidence in `docs/research/repositories.json` |
| Character import | PNG/JPEG/WebP validation, bounded decoding, original preservation and sanitized PNG; no automatic rigging claim |
| Character studio | Library, manual layer/pivot/parent/role/transform editor, face calibration, approval; EAUT specification awaiting original artwork |
| Animation | Shared deterministic Canvas engine: idle bob, nod, blink, energy mouth, actual arm-layer wave/point; no simulated walking/IK claims |
| Planning | Official OpenAI/Gemini and loopback Ollama adapters with schema/action validation; explicit fixture mode; non-AI manual-script mode |
| Speech | Imported PCM WAV offline; optional OpenAI/Edge adapters, rate, normalization, actual audio measurement/cache |
| Timeline/editor | Scene selection/reordering/duplication/deletion; frame seeking/playback; scene inspector; last-save project undo |
| Persistence | SQLite projects/revisions/history/assets/jobs, local workspace, immutable job input snapshots |
| Jobs | One workspace-owned worker, atomic queue cap/terminal states, progress, cancel/retry, restart recovery, scene-only render |
| Render | Same Canvas in browser and headless Chromium, CPU FFmpeg H.264/AAC, per-scene content/audio cache; timestamp-reset final composition |
| Export | Real MP4, WAV, SRT, VTT; FFprobe metadata and full decode checks |
| Settings/security | OS-keyring write-only secrets; sanitized validation errors; loopback backend/origin/host checks; safe paths and argument-list subprocesses |
| Desktop | Electron 45.5.0, sandbox/context isolation, no page Node APIs, single instance, workspace-aware backend reuse |

Real cloud AI/TTS adapters are implemented but **not validated by paid/live provider calls**. No key was supplied and no API call was charged. Ollama/model availability was not established. A fixed script or synthetic tone is never substituted for a failed real provider.

## Verified artifacts and tests

- `workspace/renders/offline-fixture/video.mp4`: **1080×1920**, **30 FPS**, **900 frames**, H.264/yuv420p + mono AAC/48 kHz.
- Video duration **30.000000 s**, audio duration **30.000000 s**; both stream start times **0.000000**.
- Full FFmpeg decode to null passed. SHA-256 and checks: `docs/verification/offline-fixture.json`.
- Companion WAV/SRT/VTT, aligned scene JSON and full FFprobe JSON are next to the fixture MP4.
- Fixture is original Orbit artwork with **synthetic test tones, not speech, not EAUT, not AI generation**. It has visible labels.
- Python schema/API/persistence/security/cache/cancellation/concurrency/ownership/timing/media tests pass; see final test count below.
- Vitest: **6 tests passed** (animation determinism, audio-end mouth closure, blink/arm motion, captions, workspace-aware desktop discovery).
- TypeScript no-emit check and Vite production build passed.
- Live Python Playwright E2E passed: project edit/save/reopen, actual changing canvas frames, full render and MP4 playback in Chromium, individual-scene render, settings/manual-mode controls, mobile overflow; no browser page errors.
- Actual Electron smoke passed: window UI loaded, `require`/`process` unavailable to the page, normal window close, pre-existing backend preserved.
- Dummy-secret Windows Credential Manager write/read/delete roundtrip passed (`WinVaultKeyring`); no real key value logged or returned.
- Full `npm audit --audit-level=high`: **0 known vulnerabilities** after replacing Electron 39 with 45.5.0. No equivalent Python/OS vulnerability audit is claimed.
- npm lockfile rebuilt against the public registry; `npm ci` completed without relying on the machine's private npm proxy.

**Latest Python result:** **56 passed**. Two dependency warnings remain: AnyIO's deprecated Pytest CallSpec2 alias and Starlette's deprecated HTTPX TestClient path. They are warnings, not concealed test failures.

Screenshots from actual runs: `docs/screenshots/editor.png`, `render-queue.png`, `settings.png`, `mobile.png`, `desktop.png`, `video-frame.png`.

## Corrections made during verification

Initial queue SQL placeholder error and test-harness selectors were fixed and rerun. Independent review additionally caught/fixed: fixture label removal, missing actual-audio/voice cache keys, cancellation races, mutated job input, double floating-point frame rounding, credential echo on validation, synthetic noise for blank production speech, non-atomic queue admission, duplicate-worker recovery corruption, effective narration limit bypass and wrong-workspace desktop reuse. Regression tests cover these boundaries.

Local FFmpeg 9.0.2 was observed turning digital silence into -32768 PCM when `loudnorm` was applied directly. Normalization now decodes first and bypasses loudnorm for zero samples. Direct AAC stream-copy concat also showed a 21 ms video offset; final assembly now resets timestamps/re-encodes and the verified 30-second output has zero start offsets.

## Exact acceptance blockers

1. **No original EAUT image or approved parts/logo was supplied.** `assets/characters/eaut/profile.json` is a pending specification, not invented reference artwork. Imported flat artwork needs manual facial/arm preparation.
2. **No actual AI provider/key or running local LLM was configured.** Official adapters/settings exist, but this delivery cannot truthfully claim an AI-written EAUT script was generated.
3. **No Vietnamese narration was supplied/generated.** Import Vietnamese WAV or explicitly enable/configure a supported TTS. The installed offline Windows voices are English only. Vietnamese phoneme accuracy has not been assessed.
4. Energy mouth animation and duration-proportional caption groups are not phoneme/word forced alignment. A Vietnamese audio/reference quality test is still necessary.

Workable no-key alternative: choose **manual script** (one line per scene), import owned artwork/layers and WAV narration, approve rig, render locally. This produces real video without cloud AI but is explicitly not AI script generation.

## Deferred / not implemented

- PSD/SVG import, removal/segmentation, automatic body detection, AI views/turnarounds/pose review, advanced mesh/skeletal IK.
- Walk/run/jump/dance/sit/pickup and the rest of the requested action catalog; generic keyframe authoring.
- Complete multi-character/multi-track editor, drag/trim/split/snap, redo and per-operation rig history; full English UI i18n.
- AI chat assistant/tool calling, AI image/background generation, ComfyUI/Wan image-to-video/hybrid timeline.
- Rhubarb/Piper adapters and approved voice models; Gemini TTS; phoneme visemes/manual viseme timeline.
- Music/SFX mixing, effects, audio trim/silence editing, transparent background/video, GIF/WebM/PNG-sequence export UI.
- GPU encoder selection/fallback, configurable job concurrency, cache quota/cleanup UI and monetary spending enforcement.
- Batch/templates, installer/signing/updater, fresh-machine installation tests, redistribution notices/legal review.

Do not infer these capabilities from roadmap/schema ideas or the presence of researched repositories. Only the implemented controls are shown in the app.

## Observed machine

Windows 11, Intel i5-14500 (14 cores/20 logical), approximately 16 GB RAM; Intel UHD770. No NVIDIA/CUDA or Ollama executable was detected. Python 3.14.5, Node 24.11.1, npm 11.6.2; FFmpeg/FFprobe 9.0.2 system GPL build. Playwright Chromium was already installed. No AI models were downloaded. Development reused available Python core packages in a venv; a wholly fresh Python installation has not been independently reproduced.

## Phase summary

- Phase 0: researched/documented.
- Phase 1: working offline/adapter vertical slice; **EAUT production acceptance blocked**, not complete.
- Phase 2: manual character library/rig/profile subset.
- Phase 3: scene-editor subset, not full multitrack editing.
- Phase 4: not implemented.
- Phase 5: tests/cache/recovery subset; no production installer/release clearance.

## EUNO speech update — 2026-12-04

- German dialogue now defaults to **0.75×** with a **0.55 s** pause, including parsed/AI-normalized dialogue and omitted API fields. Explicit per-turn settings remain authoritative.
- The lesson UI exposes per-German-turn speed/pause controls and a bulk slow-reading button that leaves Vietnamese turns unchanged.
- Character-role defaults now apply in the API as well as the UI: female `Trúc Ly`, male `Hải Đăng`, EUNO `Adam bựa`. Explicit voice selections are preserved.
- Actors can select a separate installed German Piper model; selecting one in the UI uses its natural timbre by default. Preview/export share voice planning and cache identity without changing job snapshots.
- **Only `de_DE-thorsten-medium` is installed on this machine.** Female/EUNO German profiles using that same model are pitch variants, not independently trained female/mascot voices. The UI states this limitation. No model was downloaded and no external AI/TTS request was made for this update.
- Missing local TTS now blocks the lesson UI instead of silently substituting silence. Explicit `silent` mode remains available through the API for labelled test fixtures.
- German readiness now excludes foreign-language/malformed configs. Installed-role recommendations only list actual German models; final German lesson-card segments retain their learning pause.
- Verification before the installer addition: **68 Python tests passed**, **8 Vitest tests passed**, TypeScript/Vite build passed. Local Piper synthesized four actual speech WAVs (normal male, slow male, slow female/cute profiles); the slow male output was over 20% longer, the three slow-profile WAVs differed, and FFmpeg fully decoded each file. These checks do **not** certify perceived clarity or naturalness.
- `python -m scripts.voice_ui_smoke` passed desktop/mobile UI checks and captured the edited voice/rate/pause payloads with **0 browser errors**. Its TTS status and preview responses are explicitly mocked; it does not claim live synthesis of the extra model named in that fixture. Existing render/media tests also passed.
- The EAUT production acceptance blockers above are not resolved by this speech update.

### Approved additional voice installation — currently blocked

- The user explicitly opted in to downloading separate offline German role voices. Selected only `de_DE-kerstin-medium` (female, 63,221,984 model bytes) and `de_DE-eva_k-x_low` (EUNO, 20,628,813 model bytes); no bulk catalog/model download.
- Upstream repository/revision: `rhasspy/piper-voices@9642c3d66c983be64ac78d7c95eaa30aee17f638`. Catalog and model cards were readable; weight redirects to `us.aws.cdn.hf.co` failed to connect. The official CAS endpoint and a public mirror were also unreachable. **Neither model was installed; the installed model directory still contains only Thorsten and its config.**
- `scripts/install_german_voices.py --allow-download` provides a bounded retry: exact two-model allowlist, pinned URLs, expected sizes/MD5 checks, staged publication with model last, archived cards and SHA-256 provenance. No mismatched existing model is overwritten and failure does not publish an unverified model. Its two mocked integrity/preservation tests passed; that is not a live-download success claim.
- If installed later, the lesson UI assigns Kerstin/Thorsten/Eva by role with natural timbre. Eva is upstream `x_low` quality and is not a purpose-trained EUNO/child voice. The model cards/dataset and training ancestry still need rights review before commercial redistribution.
- Final Python verification including the installer tests: **70 passed**, with the same two dependency deprecation warnings recorded above.
- Final UI smoke also verifies missing-TTS blocking and a deliberately delayed readiness response: a timbre selected before readiness arrives is preserved. This race was reproduced by the smoke test, fixed, and the smoke/build/Vitest checks rerun successfully.

### Kerstin installed from user download — 2026-12-04

- The user downloaded `de_DE-kerstin-medium.onnx` and its `.onnx.json` into the repository root. Both matched the pinned upstream catalog: model **63,221,984 bytes**, MD5 `0013e471e4790f35b89d140b7fec8706`; config **6,390 bytes**, MD5 `4492edc7e2a3d45887c981ccd9e0629a`.
- Verified copies were placed in `workspace/models/piper/`; the user's original files were preserved. The app now lists Kerstin and Thorsten. Eva remains uninstalled.
- The newer automatic-cast interface was not applying installed German role recommendations. Script analysis now assigns an available role model with natural timbre, without replacing explicit model selections. This retains the newer interface instead of restoring the previous manual-cast editor.
- Regression verification: **73 Python tests passed**, **8 Vitest tests passed**, TypeScript/Vite build passed.
- Through the app UI, a 14-turn café lesson was parsed, previewed and played. Its preview measured **44.931604 s**. Captured UI requests confirmed Cô Lan uses `de_DE-kerstin-medium:natural`, Minh uses `de_DE-thorsten-medium:natural`, and every German turn uses **0.75×**. EUNO's Vietnamese voice remains `Adam bựa`; German remains the labelled `cute` pitch profile.
- This verifies local synthesis/playback, not a perceptual pronunciation assessment or model-licensing clearance. The rendered MP4 is verified separately after export.

### EUNO pronunciation correction — 2026-12-04

- The user specified **“Oi Nô”**, not individual letters `E U N O`. Show audio planning now applies that pronunciation to Vietnamese TTS text (`Oino` in German), while preserving original dialogue/branding/captions and immutable input snapshots.
- Speech cache identity uses the effective spoken text. Only affected lines require new synthesis; unchanged narration reuses the existing cache. Preview and export use the same pronunciation mapping and planning path.
- Regression verification: **79 Python tests passed**, **8 Vitest tests passed**, TypeScript/Vite build passed. Tests cover brand-token boundaries/case, original spelling, cache invalidation, snapshot immutability and preview/export reuse.
- The corrected live preview measured **43.731604 s** (approximately 44 seconds). Perceptual pronunciation remains for user listening review.
- Corrected export `workspace/renders/3ba892e601924729b166e465b28aac0c/video.mp4` completed through the app and played in its video player. Verified **1080×1920**, **30 FPS**, **1,312 frames**, H.264/AAC, video **43.733333 s**, audio **43.732000 s**, both stream starts **0**, full FFmpeg decode passed. SHA-256: `4974cb4f9b1341750e2e77681ab53999f8da1b1b6f885eb35d3320a6b1ad36ca`.
- This is real local VieNeu/Piper speech with user-provided EUNO artwork. The legacy `scripts.verify_export` output contains a fixed fixture-note string; only its measured assertions/metadata apply to this export, not that hard-coded note.
- Review found that automatic Piper model recommendations could be passed as cloud-provider voice IDs. Voice resolution now keeps Piper models provider-specific, restores role defaults for cloud providers, and preserves explicit cloud voice selections. No live cloud requests were made. Final regression result: **84 Python tests passed**, **8 Vitest tests passed**, TypeScript/Vite build passed; the same two Python dependency deprecation warnings remain.

## EUNO per-scene backgrounds — 2026-12-04

- Each dialogue turn can reference a scene; `[Cảnh 1: Quầy vé sân bay]` / `[Cảnh 2: Trong toa tàu]` headers define arbitrary locations and are not spoken. Existing shows without scene backgrounds remain compatible. AI script analysis returns editable scene descriptions; omitted scene references keep the preceding scene rather than switching back to the first.
- The automatic-cast interface now offers **both background upload and explicit AI image generation** per scene, thumbnails, saved-image reuse, editable descriptions and per-turn scene selection. A labelled template remains available by choice; it is never presented as a generated image.
- Uploads accept bounded PNG/JPEG/WebP, preserve original bytes and sanitize to local PNG without creating character entries. Generation requires a separate opt-in and explicit model, sends one Images API request (`n=1`) and caches the sanitized image by provider/model/prompt/aspect ratio. Preview and MP4 reuse saved assets; rendering never generates backgrounds.
- Model discovery only reads the configured OpenAI-compatible provider's `/models`; matching IDs are **unverified candidates**, not evidence that their Images endpoint works. Manual model entry is supported. The configured provider timed out during the read-only UI check, so **no account-specific image model is confirmed** and **no live/paid image-generation call was made**.
- Official [OpenAI documentation](https://developers.openai.com/api/docs/guides/image-generation), read on this date, documents direct `/images/generations` with `gpt-image-2.5-sunburst` / `gpt-image-2.5-flare` and describes 2.6 variants. This does not establish availability on the configured proxy. This adapter currently requires a base64 raster response; URL-only output, SVG and animated output are not supported or silently fetched.
- Preview/export share `packages/animation-engine/renderer.js` for deterministic cover-cropping and scene switching. GSAP **3.14.2** is pinned and copied locally with its original license header, removing the show's CDN dependency. Script-embedded metadata is escaped so supplied names remain data rather than executable markup.
- Preview revisions now account for in-flight uploads/generation and edits during preview construction; an outdated preview blocks export until refreshed. Read-only review identified this race and scene-normalization inheritance; regression tests cover both fixes.
- Verification: **101 Python tests passed**, **10 Vitest tests passed**, TypeScript/Vite production build passed. Python tests include real Chromium canvas seeking, no external render requests, an actual MP4/full decode, upload validation, opt-in/cache behavior, provider response limits and safe errors. The same two dependency deprecation warnings remain.
- `python -m scripts.background_ui_smoke` passed desktop/mobile controls, upload/model/explicit-generation flow, preview invalidation and matching preview/export payloads with **0 browser errors**. Image APIs and media in that smoke are explicitly mocked; it made **0 external AI calls**.
- A separate live app demo parsed four turns into **airport → train**, uploaded two original **OFFLINE UPLOAD DEMO / NOT AI** test images, previewed local VieNeu/Piper speech and exported `workspace/renders/aa8c42efd3b2432890df01bc18da0688/video.mp4`. The scenery is test artwork, **not AI output and not approved EAUT reference art**. Measured media verification is recorded in `docs/verification/background-upload-demo.json`.
- Paid provider compatibility, visual quality of real generated backgrounds and the earlier EAUT production acceptance blockers remain unverified.

### Saved image-model configuration — 2026-12-04

- From the user's supplied provider list, selected **`gpt-image-2`** for background generation. Added a persistent `openaiImageModel` setting and a separate **Model tạo ảnh nền (Images API)** control; the scene editor loads this saved default without overwriting a manually entered model while settings load.
- Saved through the live app UI and read back: image model **`gpt-image-2`**, script model **`gpt-6.2-astra`** unchanged, existing base URL and configured key preserved. Saving/reopening settings does not grant image-generation permission or send any external AI request.
- Official [GPT-Image-2 model documentation](https://developers.openai.com/api/docs/models/gpt-image-2) confirms image output and `/images/generations`, but marks it **deprecated**. [GPT Image 1.5](https://developers.openai.com/api/docs/models/gpt-image-1.5) is marked shut down at OpenAI on December 1, 2026. A proxy's listed IDs may be independently mapped; the user's listing is not proof of actual generation compatibility.
- Verification: **102 Python tests passed**, **10 Vitest tests passed**, TypeScript/Vite build passed. Updated mocked UI smoke verifies save/reload persistence, unchanged script model, automatic use of the saved image default, explicit generation and **0 browser errors / 0 external AI calls**. The same two Python dependency warnings remain. No live image-generation request was made.

### Live 90-second train-lesson attempt — 2026-12-04

- The user approved a full production and live AI background requests for the four-scene, 30-turn train lesson. Script and scene descriptions are saved under `workspace/productions/euno_train_90s_20261204/`.
- The first image request timed out. Read-only diagnostics found that the Windows automatic proxy configuration supplied a network route that the Python process was not using. A no-key request through that route received HTTP 401, confirming connectivity without generating images.
- The backend was restarted with that system-selected proxy in its **process environment only**, retaining the provider URL/key and bypassing loopback addresses. No global Windows proxy setting was changed. A future launch must inherit the appropriate proxy route as well.
- Authenticated `/models` then returned the provider's three image IDs. A subsequent `gpt-image-2` generation request returned **HTTP 403**; **no generated image was received**. The other three scenes were not requested, and no provider-side billing assertion is made.
- The user explicitly chose to retain `gpt-image-2` and wait for provider-side image access rather than switching models or substituting uploads/fixtures.
- The app completed the full local VieNeu/Piper narration preview: **88.396979 seconds**, 30 turns, four scenes; all 13 German turns use **0.75×** with **0.55 s** pauses. Audio fully decoded. The preview's template scenery is a timing placeholder, not a delivered AI-background video.
- `narration_90s.wav` preserves that speech and adds a **1.603021 s** closing hold, measured at **90.000 s**, full decode passed. The resumable show data includes the corresponding final pause; the existing app preview remains the earlier 88.396979-second timing version.
- Production remains **blocked by image access**, not complete. No replacement-template MP4 was exported. `production.json` records resumable settings and the outstanding four images.
