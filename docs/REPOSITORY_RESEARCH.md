# Mascot AI Studio — repository research

Research date: **2026-12-01 (UTC)**. Scope: the 17 repositories requested by the project owner. This is a research snapshot, not a claim that upstream software was installed, tested, or legally cleared.

## Decision for implementation

**Build the CPU MVP with React + FastAPI + an original, shared deterministic Canvas 2D renderer + headless Chromium frame export + the existing FFmpeg executable.** Do not fork a complete upstream editor or include a diffusion model in the critical path.

- Preview and export must import the same `packages/animation-engine/renderer.js`. Its output is a function of an immutable project snapshot, assets, seed, and frame index; not wall-clock time.
- Start with original geometric mascots or user-owned transparent PNG parts, a small declarative rig/pose schema, gestures, blinks, camera transforms, captions, and uploaded/recorded audio.
- Audio-envelope mouth opening is an **approximation**, not phoneme recognition. Offer optional Rhubarb JSON import/CLI integration for real audio-to-viseme analysis.
- Real TTS is optional and explicitly configured. Uploaded narration is the license-conservative, offline baseline. Do not silently substitute fixtures for a failed provider.
- The existing FFmpeg is **GPL-3.0-or-later**, not an LGPL-only build; use it as an independently installed command-line program and do not bundle it by default. Distribution still needs a specific compliance review.
- Keep remote image/TTS/LLM/video requests opt-in, with explicit provider, cost, and privacy information. Do not install ComfyUI, download models, or invoke paid APIs for the MVP.
- Motion Canvas is the best permissively licensed *higher-level animation alternative*, but its stock FFmpeg exporter has a separate GPL declaration. Remotion is technically attractive but not a license-neutral default for a redistributable studio product.
- No HyperFrames requirement: this deliverable is an application choosing its own rendering engine, not a request to author a HyperFrames film.

These are engineering recommendations, not measured throughput or legal advice.

## Method and evidence

For **every repository**, direct unauthenticated GitHub HTTP requests retrieved:

1. `GET /repos/{owner}/{repo}`: existence, canonical owner/name, default branch, archive state, metadata license, and push timestamp.
2. `GET /repos/{owner}/{repo}/commits?per_page=1`: latest default-branch commit SHA and **committer date**.
3. `GET /repos/{owner}/{repo}/git/trees/{branch}?recursive=1`: root/source structure and manifest/license discovery. All 17 tree responses reported `truncated: false`.
4. Commit-pinned `raw.githubusercontent.com` README, license and dependency manifests; selected source/licensing documents where needed.

All 17 requested repositories resolved successfully (HTTP 200 after canonicalization). `calesthio/OpenMontage` now resolves to **OpenMontageInc/OpenMontage**. OpenCut capitalization resolves to **OpenCut-app/OpenCut** and **OpenCut-app/opencut-classic**.

Machine-readable evidence, commit pins, inspected file paths and unresolved issues: [`research/repositories.json`](research/repositories.json). Given a record's `canonical_repo`, `latest_commit.sha`, and inspected path, its immutable source URL is `https://raw.githubusercontent.com/{canonical_repo}/{sha}/{path}`.

**Evidence labels:** **Verified** means observed in API data or file text. **Upstream claim** means documented by upstream but not reproduced here. **Assessment** means our inference. A README claim of speed, feature completeness, “100% green tests,” or production quality is not an independent benchmark.

No repositories were cloned; no packages or models were installed. No API keys, private files, or paid generation services were accessed.

## Existence, activity, and licensing snapshot

Dates below are latest **default-branch commit dates**, not stars, `updated_at`, releases, or last push. Exact timestamps/full SHAs and differing push dates are preserved in the JSON.

| Requested repository | Default branch | Latest commit, UTC | Code licensing verified from files | MVP disposition |
|---|---|---|---|---|
| [calesthio/OpenMontage](https://github.com/OpenMontageInc/OpenMontage) | `main` | [2026-11-16 · `2e003e6`](https://github.com/OpenMontageInc/OpenMontage/commit/2e003e65fa99a0f329478a2c1cdcf26bc481933a) | AGPLv3 | Architecture reference; do not copy into a permissive core |
| [theGoodB0rg/VideoMascot](https://github.com/theGoodB0rg/VideoMascot) | `main` | [2026-09-25 · `de10f90`](https://github.com/theGoodB0rg/VideoMascot/commit/de10f90e3d17783aae7fb397a26744d83a284557) | **Ambiguous:** README MIT; npm ISC; no dedicated license file discovered | Ideas only until clarified |
| [cgallic/cartoonimator](https://github.com/cgallic/cartoonimator) | `main` | [2026-07-23 · `12a1e8a`](https://github.com/cgallic/cartoonimator/commit/12a1e8a3aafa0211cbca9b1765f5b94bda2df262) | MIT | Strong CPU-pipeline reference |
| [Lianhahaha/Flick](https://github.com/Lianhahaha/Flick) | `main` | [2026-11-30 · `9c7af56`](https://github.com/Lianhahaha/Flick/commit/9c7af5674a503c21c445bfd4ea7f2103cbee6a96) | MIT own code; third parties separate | Useful prototype reference, not a standalone mature engine |
| [Inochi2D/inochi-creator](https://github.com/Inochi2D/inochi-creator) | `v0_8` | [2025-03-12 · `dba6081`](https://github.com/Inochi2D/inochi-creator/commit/dba60811cff224f8cc9ce367b1d9291bfa5f7640) | BSD-2-Clause; branding exception | Optional external authoring tool later |
| [Inochi2D/inochi2d](https://github.com/Inochi2D/inochi2d) | `main` | [2026-11-25 · `08aa172`](https://github.com/Inochi2D/inochi2d/commit/08aa172c65b2f908aa8393301ce6fa85415da4d7) | BSD-2-Clause; web adapter manifest inconsistency | Advanced mesh rigging later |
| [pixijs/pixijs](https://github.com/pixijs/pixijs) | `dev` | [2026-11-30 · `5e6694b`](https://github.com/pixijs/pixijs/commit/5e6694b9b23ba16d0449d3a7a2ff053d8ed9aaa5) | MIT | Good optional GPU scene graph, not needed initially |
| [remotion-dev/remotion](https://github.com/remotion-dev/remotion) | `main` | [2026-12-01 · `1833a70`](https://github.com/remotion-dev/remotion/commit/1833a70ba05511987f29338e4a4b32e6b9a64e1d) | Custom Remotion License | Defer pending business/license decision |
| [motion-canvas/motion-canvas](https://github.com/motion-canvas/motion-canvas) | `main` | [2026-07-02 · `7b91435`](https://github.com/motion-canvas/motion-canvas/commit/7b91435c301d530351dcf5ebb91dd139c002e405) | MIT core/2d; **GPLv3 exporter** | Best higher-level optional alternative |
| [FFmpeg/FFmpeg](https://github.com/FFmpeg/FFmpeg) | `master` | [2026-11-30 · `f45a79f`](https://github.com/FFmpeg/FFmpeg/commit/f45a79f62997ee2ee23611a121ec67325e8a7395) | LGPL-2.1+ baseline; build-dependent GPL/nonfree | Essential external executable |
| [Comfy-Org/ComfyUI](https://github.com/Comfy-Org/ComfyUI) | `master` | [2026-12-01 · `3b91771`](https://github.com/Comfy-Org/ComfyUI/commit/3b9177116cf537d4b31b5d09662743767dc60fa6) | GPLv3; nodes/models independent | Optional separately operated asset service |
| [Wan-Video/Wan2.2](https://github.com/Wan-Video/Wan2.2) | `main` | [2026-09-21 · `1ea34ff`](https://github.com/Wan-Video/Wan2.2/commit/1ea34ff48f87168174e12956e200b1d908b1c5ff) | Apache-2.0 code; README also grants model license, with caveats | Not suitable for this machine's MVP |
| [DanielSWolf/rhubarb-lip-sync](https://github.com/DanielSWolf/rhubarb-lip-sync) | `master` | [2025-04-03 · `9b9573c`](https://github.com/DanielSWolf/rhubarb-lip-sync/commit/9b9573cd21b253c9ba58739bbd1aa0b50b991bff) | MIT plus permissive bundled dependencies | Recommended optional CPU lip-sync CLI |
| [rany2/edge-tts](https://github.com/rany2/edge-tts) | `master` | [2026-12-01 · `f1c56ee`](https://github.com/rany2/edge-tts/commit/f1c56ee5e1bf7170dad9df503a80f2d4f7585128) | LGPL-3.0-only + MIT file | Optional online provider, not offline baseline |
| [OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl) | `main` | [2026-11-30 · `a95d40d`](https://github.com/OHF-Voice/piper1-gpl/commit/a95d40da48580e4052988dd1cdc87e6873ec6c8c) | GPL-3.0-or-later engine; voices separately reviewed | Optional external local TTS |
| [opencut-app/opencut](https://github.com/OpenCut-app/OpenCut) | `main` | [2026-09-24 · `e668010`](https://github.com/OpenCut-app/OpenCut/commit/e668010778568641babef2cc40be4703ae6916d6) | MIT | Rewrite/reference only |
| [opencut-app/opencut-classic](https://github.com/OpenCut-app/opencut-classic) | `main` | [2026-05-17 · `cf5e79e`](https://github.com/OpenCut-app/opencut-classic/commit/cf5e79e919144200294fb9fed22a222592a0aeea) | MIT | Archived; UI reference, not product base |

All repositories except `opencut-classic` had `archived: false`. “Not archived” does not establish an SLA or active maintenance. In particular, Inochi Creator and Rhubarb have older default-branch tips despite later metadata push timestamps.

## Individual evaluations

### 1. OpenMontage

**Verified:** [README](https://github.com/OpenMontageInc/OpenMontage/blob/2e003e65fa99a0f329478a2c1cdcf26bc481933a/README.md), `LICENSE`, `requirements.txt`, `setup.py`, and `remotion-composer/package.json`. Python orchestration in `lib/`, `tools/`, `pipeline_defs/`, `schemas/`, `scripts/`; `backlot/` local storyboard server; React/Remotion composer; extensive agent/skill content and tests. Python 3.10+, FFmpeg and Node are documented prerequisites. Dependencies include Pydantic, YAML/JSON schema, Pillow, NumPy, FastAPI/Uvicorn, Google/OpenAI clients; the composer depends on Remotion 4.x and React 18.

**Upstream claims/features:** multi-pipeline research/script/assets/composition, provider routing, budget controls, approval gates, checkpoints and post-render inspection. CPU/stock-footage paths exist alongside cloud generation and optional local GPU workflows; it is not a single offline mascot engine.

**Assessment:** valuable inspiration for immutable manifests, approvals, resumability and media validation, but enormous orchestration/dependency scope for this MVP. AGPL code and Remotion/service dependencies require separate decisions. Do not copy its agent instructions or execute generated scripts. Its marketing quality claims were not reproduced.

### 2. VideoMascot

**Verified:** [README](https://github.com/theGoodB0rg/VideoMascot/blob/de10f90e3d17783aae7fb397a26744d83a284557/README.md), `pyproject.toml`, `package.json`, and source tree. Python `src/videomascot/{core,models,animation,compositor,pipeline}` has bones, slots, schemas, sequencing, procedural animation, sprite compositing and FFmpeg overlay interfaces. Additional Three.js brick-character code is under `src/three_mascot/`. Python 3.10+, Pydantic, NumPy, Pillow and **edge-tts** are declared; npm depends on Three.js and puppeteer-core.

**Upstream claims/features:** layered 2.5D puppets, FK/IK, mouth cues, alpha output, raw RGBA streaming and a standalone HTML inspector. “9 visemes,” speed multipliers, constant-memory rendering and fully green tests are upstream descriptions, not validated measurements; listed mouth labels are not a rigorously established fixed nine-state contract.

**Assessment:** close functional inspiration, plausible CPU suitability, but **not cleared for reuse**: README says MIT, npm says ISC, no dedicated license file was found in the complete tree, and Python metadata has no license grant. Assets include brand-like brick minifigures; neither copyright nor trademark permission should be assumed. Mandatory edge-tts also weakens an offline-default dependency policy.

### 3. cartoonimator

**Verified:** [README](https://github.com/cgallic/cartoonimator/blob/12a1e8a3aafa0211cbca9b1765f5b94bda2df262/README.md), `LICENSE`, `pyproject.toml`, `src/cartoonimator/scene.py`, source structure. Python 3.11+, version 0.1.0, beta classifier; core dependencies are Pillow, PyYAML and requests. Modules cover scene rendering, face overlays, mascot/anchor loading, Rhubarb, FFmpeg utilities, browser anchor tagging, optional TTS and optional paid image-library generation.

**Upstream workflow:** pose PNG + mouth/eye anchors + audio → Rhubarb cues → Pillow overlays → FFmpeg MP4; documented `cartoonimator render`, `demo`, `tag`, cut and music-mix commands. No GPU required for its described render path.

**Assessment:** the clearest small CPU reference. Limitations are explicit: static body poses, pose cuts rather than a full editor, batch rather than realtime, no comprehensive camera/effects system. A Python-only renderer would duplicate the browser preview, so use the architecture idea rather than making it our render backend. MIT code is reusable with notices; Kai is explicitly an upstream brand character and should not become our default artwork.

### 4. Flick

**Verified:** [README](https://github.com/Lianhahaha/Flick/blob/9c7af5674a503c21c445bfd4ea7f2103cbee6a96/README.md), `LICENSE`, `NOTICE.md`, `requirements-dev.txt`, `docs/licensing.md`, `docs/rig-c.md`, `scripts/bootstrap.ps1`. Created 2026-11-18; README explicitly calls it a **prototype**. Layout: `voice/`, `patches/`, `scripts/`, `rig-demo/`, skills and third-party notices, rather than a self-contained app dependency manifest. Dev requirements are pytest/Pillow. Full workflow requires external ReelMimic, Node/Chrome, Python/FFmpeg; rig-c adds Bun.

**Upstream workflow:** Windows bootstrap, local speech, Rhubarb mouth mapping, anime-cel rendering, skeletal rig sprite sheets, agent director patches. Several integrations and multi-character dialogue are explicitly unfinished.

**Assessment/caveats:** relevant precedent for headless Canvas and sprite-sheet composition, but patch-based upstream integration is fragile. Despite README prose claiming exact reproducibility, the bootstrap runs an unpinned `git clone --depth 1` for ReelMimic. It downloads **legacy `rhasspy/piper` 2023.11.14-2**, not the requested modern GPL Piper engine: do not transfer its “Piper is MIT” statement to `piper1-gpl`. Its lessac voice has a significant upstream licensing warning. Spine official editor/runtime terms and noncommercial sample art are separately flagged in Flick's own docs.

### 5. Inochi Creator

**Verified:** [README](https://github.com/Inochi2D/inochi-creator/blob/dba60811cff224f8cc9ce367b1d9291bfa5f7640/README.md), `LICENSE`, `dub.sdl`. Native D desktop rigging app in `source/creator/`, resources in `res/`, packaging in `build-aux/`. Dependencies include inochi2d ~0.8.7, SDL, imgui bindings, PSD/Krita loaders, facetrack and math packages. Windows source builds need D/LDC, VS C++ tools and CMake; README warns of dependency synchronization/manual local overrides.

**Features:** layered-texture mesh rig authoring for realtime/VTuber puppets. BSD-2-Clause code; README explicitly reserves official branding and asks third-party packages to use barebones branding.

**Assessment:** UHD770 is a plausible graphics device for modest 2D authoring, but **not tested**. Useful external rig-authoring option later, not a React component or ready headless export API. Older default branch and version mismatch with the evolving SDK mean format/version compatibility must be proven, not assumed.

### 6. Inochi2D SDK

**Verified:** [README](https://github.com/Inochi2D/inochi2d/blob/08aa172c65b2f908aa8393301ce6fa85415da4d7/README.md), `LICENSE`, `dub.sdl`, and both `web/*/package.json` files. D bring-your-own-renderer mesh/parameter runtime, `source/`, `include/`, `modules/inp`, Godot integration, technical docs, and TypeScript/Pixi web wrappers. Current manifest requires LDC >=1.40.0, with numath, SIMD intrinsics, gamut and NuRT/memory packages. C FFI/dynamic and WASM configurations are documented.

**Hardware/integration:** upstream documents SSE4+/NEON and about 1 GB for bigger models; GPU need depends on backend. WebAssembly source builds need a patched runtime/toolchain currently documented as Linux-only; precompiled artifacts may avoid this, but were not tested.

**Assessment:** better long-term deformation/rigging than simple rigid PNG parts, with substantially higher integration and authoring cost. BSD code is favorable. `web/inochi2d-pixijs/package.json` declares **ISC** while the root/TypeScript binding declare BSD-2-Clause; verify per-component terms before redistribution. Puppet artwork has independent rights.

### 7. PixiJS

**Verified:** [README](https://github.com/pixijs/pixijs/blob/5e6694b9b23ba16d0449d3a7a2ff053d8ed9aaa5/README.md), MIT `LICENSE`, `package.json` (8.23.0). TypeScript scene graph, sprites/text/assets, filters, masks and WebGL/WebGPU render systems under `src/`; tests/examples/playground are present. Dependencies include earcut, eventemitter3, colord, XML/SVG parsing and GIF support.

**Assessment:** mature general-purpose 2D rendering foundation with good extension points, but not an editor, audio-to-mouth system, or complete video encoder. Integrated GPU may handle modest scenes; headless graphics and drivers need tests. Do **not** infer a Canvas2D fallback from old Pixi versions: the inspected README advertises WebGL/WebGPU. A manually clocked renderer would still be needed for deterministic export. Native Canvas 2D is simpler for the initial CPU-first renderer.

### 8. Remotion

**Verified:** [README](https://github.com/remotion-dev/remotion/blob/1833a70ba05511987f29338e4a4b32e6b9a64e1d/README.md), `LICENSE.md`, root/core/renderer manifests. Extensive React/TypeScript monorepo with `packages/core`, `player`, `renderer`, `cli`, compositor, bundler, cloud and many media helpers. Core/renderer version at the pin: 4.0.548. Renderer declares Node/Bun integration, React peers and platform-specific native compositor packages.

**Features/fit:** frame-driven React compositions, reusable player, local rendering, automation and cloud options. CPU rendering is technically feasible; memory/concurrency limits and renderer/browser installation must be managed on 16 GB. It does not automatically supply mascot rigging or lip-sync.

**License blocker:** custom two-tier license, not MIT/OSI-permissive. Free eligibility includes individuals, nonprofits, evaluation, and for-profit organizations with up to **3 employees**. Other organizations need a company license. The inspected text also disallows copying/modifying Remotion to sell/rent/license one's own derivative of Remotion; an application/editor embedding it requires use-case review. Do not conflate “free for an individual to make a video” with unrestricted product redistribution. Some packages have their own license files. No license was purchased or assumed.

### 9. Motion Canvas

**Verified:** [README](https://github.com/motion-canvas/motion-canvas/blob/7b91435c301d530351dcf5ebb91dd139c002e405/README.md), root MIT `LICENSE`, root/core/2d/ffmpeg manifests, exporter server source. TypeScript generator-driven animation with real-time editor, Canvas 2D renderer, browser custom-element player and Vite integration. `core`/`2d` are 3.17.2 and declare MIT; UI uses Preact. Dependencies include chroma-js, code highlighting, MathJax and SVG path parsing.

**Assessment:** suitable for sophisticated programmatic explainers and reusable animation helpers on CPU. Generator/timeline state and framework-specific scene/project compilation add complexity when mapping a user-editable JSON document to a seekable product UI. React-like TSX here is not automatically ordinary React DOM.

**Important package boundary:** `packages/ffmpeg/package.json` declares **GPLv3** and depends on `ffmpeg-ffprobe-static`/`fluent-ffmpeg`. The inspected exporter sets paths to those bundled executables. Root MIT is not a license clearance for that exporter or its binaries. If adopted later, evaluate MIT core/2d plus an independently implemented capture/encoding bridge, not an unreviewed stock exporter.

### 10. FFmpeg

**Verified:** [README](https://github.com/FFmpeg/FFmpeg/blob/f45a79f62997ee2ee23611a121ec67325e8a7395/README.md), `LICENSE.md`, configure/build entry point and full root tree. C libraries in `libavcodec`, `libavformat`, `libavfilter`, `libavutil`, `libswscale`, `libswresample`; CLI programs in `fftools/`; tests and docs. No Python/npm dependency manifest applies: features and external codec libraries are selected by `configure`.

**Integration:** excellent local CLI for frame encoding, muxing, audio normalization/mixing, scaling and ffprobe validation. Pass argument arrays through subprocess APIs, not interpolated shell commands. Support explicit executable paths, cancellation, bounded logs and machine-readable progress.

**Actual local executable verified:** `ffmpeg -version` and `ffmpeg -L` returned `9.0.2-full_build-www.gyan.dev`, `--enable-gpl --enable-version3 --enable-static`, libx264/libx265 and many other libraries; license output says **GPL version 3 or later**. Encoder availability does not establish hardware encoder functionality or codec patent clearance.

**Assessment:** essential, mature component. Prefer user-installed executable separation; bundling GPL binaries requires source/notices/compliance, and `--enable-nonfree` builds may be unredistributable. The GitHub repository is a mirror; README directs upstream contributions elsewhere.

### 11. ComfyUI

**Verified:** [README](https://github.com/Comfy-Org/ComfyUI/blob/3b9177116cf537d4b31b5d09662743767dc60fa6/README.md), GPLv3 `LICENSE`, `requirements.txt`, `pyproject.toml`, `comfy/cli_args.py`. Python execution graph and model backends in `comfy/`, `comfy_execution/`, nodes/custom nodes, aiohttp server/API, packaged frontend, workflows and tests. Dependencies include Torch, Transformers, safetensors, NumPy/SciPy, aiohttp, SQLAlchemy and several separately packaged Comfy components.

**Verified options/features:** JSON workflows, queue/API integration, custom nodes, explicit `--cpu` (“slow”), `--offline` and `--disable-partner-nodes`. Source explicitly warns deterministic Torch mode may not make all outputs deterministic.

**Assessment:** integrate only as a separately configured local/remote asset-generation service later, importing approved stills into deterministic animation. CPU support is not evidence of usable diffusion-video speed. UHD770 is not the Intel Arc support mentioned in installation docs. Custom nodes execute code and bring their own licenses/security risks; imported workflows/model URLs must not auto-install anything. GPL engine, frontend packages, nodes, model weights, adapters and partner-service terms all need separate review.

### 12. Wan2.2

**Verified:** [README](https://github.com/Wan-Video/Wan2.2/blob/1ea34ff48f87168174e12956e200b1d908b1c5ff/README.md), Apache-2.0 `LICENSE.txt`, `requirements.txt`, `pyproject.toml`. Python `generate.py`, `wan/{text2video,image2video,textimage2video,speech2video,animate}.py`, model/VAE/text modules and distributed FSDP/Ulysses helpers. Dependencies include Torch >=2.4, Diffusers, Transformers, Accelerate, OpenCV, flash-attn and imageio/FFmpeg; requirement files differ in exact version constraints.

**Upstream hardware:** documented 5B 720p path needs at least **24 GB VRAM** with offloading/conversion; documented A14B T2V/I2V and S2V examples specify **80 GB VRAM**. `--t5_cpu` offloads a component; it is not a CPU-only guarantee for the whole model. Upstream's “under 9 minutes for 5 seconds” is a GPU claim, not a forecast for this PC.

**Assessment:** unsuitable for the i5/16 GB/UHD770 MVP; model downloads alone would be substantial. Diffusion can create assets or external clips later, not guarantee locked mascot identity or a seekable editable rig. README's License Agreement says repository models are Apache-2.0 and includes usage-responsibility/restriction wording. Exact downloaded model cards, ancillary encoders/pose/SAM weights and variants still need review. Attempts to retrieve TI2V-5B and Animate-14B model cards from Hugging Face failed with **ECONNREFUSED**; those cards were **not verified**.

### 13. Rhubarb Lip Sync

**Verified:** [README.adoc](https://github.com/DanielSWolf/rhubarb-lip-sync/blob/9b9573cd21b253c9ba58739bbd1aa0b50b991bff/README.adoc), extensive `LICENSE.md`, root and `rhubarb/CMakeLists.txt`, source/dependency tree. C++17/CMake CLI with bundled PocketSphinx, Flite, WebRTC audio utilities and other permissive components; CMake also uses Boost and fetches GoogleTest for builds. License file explicitly covers dependencies and says generated cue data belongs to the user.

**Verified CLI contract:** WAV/Ogg input; `-f json`, `-r pocketSphinx` for English or `-r phonetic` for non-English, optional dialogue file, 6–9 mouth positions, `--machineReadable` JSON status and bounded `--threads`. Windows releases are documented.

**Assessment:** strongest optional offline lip-sync component. Non-English/Vietnamese should use phonetic mode with a quality warning; it is not Vietnamese speech transcription or a forced aligner. A versioned external executable avoids native compilation. Mature narrow tool but default-branch tip is April 2025; no current binary was installed/tested here.

### 14. edge-tts

**Verified:** [README](https://github.com/rany2/edge-tts/blob/f1c56ee5e1bf7170dad9df503a80f2d4f7585128/README.md), `LICENSE`, `pyproject.toml`. Python >=3.9, aiohttp/certifi/tabulate/typing-extensions; source includes service communication/protocol, DRM helper, voice discovery, subtitles, CLI and playback. Exposes async/sync Python and `edge-tts --write-media ... --write-subtitles ...`.

**License/service boundary:** current package is **LGPL-3.0-only AND MIT**; MIT applies only to `src/edge_tts/srt.py`. It invokes **Microsoft's online** Edge speech service. No locally installed Edge browser/API key is needed according to metadata, but this is not offline/local synthesis, a Microsoft commercial service contract, or a guaranteed service SLA.

**Assessment:** low local compute and convenient multilingual provider, but network/privacy/availability and service authorization/output rights need explicit review. Upstream documents errors such as `NoAudioReceived` and custom SSML limitations. Optional opt-in adapter only; cannot be the reliable offline default.

### 15. Piper (`piper1-gpl`)

**Verified:** [README](https://github.com/OHF-Voice/piper1-gpl/blob/a95d40da48580e4052988dd1cdc87e6873ec6c8c/README.md), GPL `COPYING`, `pyproject.toml`, `setup.py`, and `docs/{LICENSING,COMMERCIAL_USE,VOICES,CLI}.md`. Fast local ONNX TTS with embedded espeak-ng phonemization, Python CLI/API/HTTP server, native `libpiper/` and optional training code. Setup identifies version 1.8.0, **GPL-3.0-or-later**, ONNX Runtime/pathvalidate; GPU is optional. CLI docs note repeated startup/model-loading cost.

**Critical voice caveat:** current upstream licensing docs state that it grants **no license of its own over voices**, that dataset lines are not necessarily weight licenses, and the complete fine-tuning ancestry matters. They specifically flag Lessac Blizzard 2013 research/noncommercial terms and lessac-derived voices. They list replacement/retrained bases and mention late-2026 retraining without changing filenames; pin actual model revision/hash and archive its card, not just a voice name. `vi_VN-vais1000-medium` is listed in its commercial-use guide, but the actual weight/card revision was not independently retrieved here.

**Assessment:** feasible CPU TTS option after explicit installation and model approval, not mandatory MVP. Separate process operation is preferable for an optional GPL tool, but is not blanket legal immunity. Do not equate legacy MIT `rhasspy/piper` with this repository. README seeks maintainers; setup classifier still says Alpha, so activity alone is not a stability guarantee.

### 16. OpenCut current

**Verified:** [README](https://github.com/OpenCut-app/OpenCut/blob/e668010778568641babef2cc40be4703ae6916d6/README.md), MIT `LICENSE`, Cargo workspace, desktop Cargo, web/API package manifests. **Ground-up rewrite**, not the old Next.js editor. Current layout has `apps/desktop` Rust/GPUI 0.2.2 UI shell, `apps/web` React 19/Vite 8/TanStack Start, `apps/api` Elysia/Cloudflare Wrangler and planned `crates/`.

**Upstream explicitly future-facing:** Editor API, plugins, Rust cross-platform core, MCP, headless mode and scripting tab are described as “what's coming.” README says outside contributions are not yet set up while architecture is designed, and the hosted editor still runs classic.

**Assessment:** do not claim the requested headless/editor API already exists or use it as the MVP SDK. Permissive code but high rewrite churn; broad native/cloud build stack. A timeline/inspector layout can inspire UX; browser/desktop GPU behavior was not tested.

### 17. OpenCut classic

**Verified:** [README](https://github.com/OpenCut-app/opencut-classic/blob/cf5e79e919144200294fb9fed22a222592a0aeea/README.md), MIT `LICENSE`, root/web package manifests and Cargo workspace. API metadata marks it **archived**, and README says no longer maintained. Next.js/React app, timeline/project/media UI, Rust GPU compositor/effects/masks and WASM migration; GPUI desktop in progress. Dependencies include Zustand, Mediabunny, waveform tooling, Drizzle/Postgres, auth, Redis clients and opencut-wasm. Docker DB/Redis are optional for frontend-only work but documented for full setup.

**Assessment:** useful editor UX/reference structure, not a lightweight deterministic mascot SDK. README explicitly warns contributors away from preview/export because of renderer refactoring. CPU export support and stable headless APIs were not established. Taking the full app would inherit an archived rendering transition, substantial data/auth infrastructure and transitive licenses.

## Engine comparison and CPU architecture

| Choice | Strength | Cost/limitation | License decision |
|---|---|---|---|
| Original Canvas 2D | Small dependency surface, same preview/export function, direct JSON control | We implement rigging, keyframes, audio cues, capture and UX | Best baseline; app-owned code/assets |
| Motion Canvas core/2d | Existing vectors, tweening, signals, scene tools, voice-over synchronization | Generator state/compilation and embedding need an adapter; not a full mascot editor | MIT core; avoid assuming GPL exporter is MIT |
| Remotion | Excellent React composition/player/render ecosystem | Browser/native dependencies, concurrency budget, no built-in mascot rigging | Custom/company/derivative-use review first |
| PixiJS | Efficient sprites, filters, meshes and scene graph | WebGL/WebGPU/headless-driver dependency; still needs timeline/audio/export | MIT with retained notices |
| Inochi2D | Sophisticated deformed layered puppets | External rigging, format versions, D/WASM bindings and renderer integration | BSD core; model/adapter/branding review |

### Recommended contracts

1. **Document:** versioned JSON; scenes, layers, original/user asset references, camera/pose/gesture tracks, captions, audio and mouth cues. No executable code or arbitrary remote file paths.
2. **Renderer:** `renderFrame(ctx, snapshot, frameIndex, assets)`; `t = frameIndex / fps`. Seed procedural behavior per scene. Compute state directly or deterministically replay from a fixed origin; never depend on preview playback history.
3. **Browser capture:** separate local export page loads the same engine and frozen scene; await images and `document.fonts.ready`; explicitly call frame render then capture the exact canvas. Disable CSS/wall-clock animations and remote asset fetching.
4. **Worker:** one export at a time initially; bounded frame queue/backpressure to FFmpeg; scoped job scratch paths, immutable snapshot, cancellation, cleanup, progress and error states. Cache **per scene** using content/renderer/asset hashes.
5. **Media:** FFmpeg mux/encode using explicit duration/frame count; FFprobe validates dimensions, frame rate, duration, codecs and audio. Keep any licensed music attribution attached to the project/export record.
6. **Optional adapters:** uploaded cues or external Rhubarb; separately configured Piper; explicit opt-in online speech/LLM/image providers; optional future ComfyUI endpoint. Never execute AI-generated JavaScript, Python, commands or installation instructions.

### Hardware expectations — assessment, not benchmark

The supplied i5-14500/16 GB/UHD770 should be a sensible target for modest Canvas scenes and software FFmpeg encoding. Start with **1280×720, 24 fps**, bounded duration and one worker; add 1080p/vertical presets after measurement. Headless Chromium and encoding both consume RAM; don't buffer entire clips as raw frames.

At 1280×720 RGBA, one frame is 3,686,400 bytes (~3.52 MiB); 60 seconds at 24 fps would be ~4.94 GiB of raw pixels. Streaming is therefore a correctness/resource requirement, not merely an optimization. PNG staging adds disk/time overhead and should be bounded and cleaned. GPU encoder names in FFmpeg configuration do not prove a working driver/device path; software encoding is the predictable baseline.

## Blockers and verification limits

- **VideoMascot licensing ambiguity:** obtain an explicit applicable license/copyright/asset grant before copying or vendoring.
- **Actual voice rights:** neither engine license nor a model's filename clears a voice. Lessac-derived models are a specifically identified risk; no voice/model was downloaded or approved.
- **Wan model cards inaccessible:** Hugging Face requests failed with ECONNREFUSED; repository license/README were available, exact external model/ancillary cards were not.
- **Distribution plan unknown:** external-tool invocation, source release, bundled binaries and hosted derivatives have different compliance implications. A legal/distribution review is needed before release, particularly FFmpeg/Piper/ComfyUI/AGPL/Remotion.
- No upstream builds, test suites, downloads, paid services, quality benchmarks, GPU inference, or end-to-end exports were executed during this research. Test-file presence is evidence of structure, not test results.
- `docs/IMPLEMENTATION_STATUS.md` was not yet present when checked during this research; only the three research deliverables were created here. Application implementation and tests belong to the implementing session.
- No upstream mascot, screenshot, sample voice or test artwork was accepted as an approved EAUT brand reference. Use explicitly approved project assets or clearly labelled original/test fixtures.
