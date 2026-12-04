# Third-party license and rights review

Research snapshot: **2026-12-01**. This is a pre-implementation selection/compliance register, **not** a complete notice bundle, dependency SBOM, or legal opinion. “Reviewed” does not mean “included in the application.” Nothing from these repositories was installed or vendored by the research task.

Commit-pinned evidence and inspected paths: [`research/repositories.json`](research/repositories.json). Architecture/fit analysis: [`REPOSITORY_RESEARCH.md`](REPOSITORY_RESEARCH.md).

## MVP policy

Use original application/renderer code, original or user-approved artwork, an ordinary React/FastAPI stack, and the user's independently installed FFmpeg executable. Uploaded narration works without a model/service license decision. Make Rhubarb and TTS providers optional.

Do not present the product as “all MIT” or “license-free.” The installed FFmpeg reports **GPL-3.0-or-later**. React/FastAPI/browser automation/Chromium and every package actually selected must be recorded at their installed versions with their own transitive notices before distribution; this repository survey does not clear an as-yet-unselected lockfile.

## Reviewed repositories

| Repository/component | Verified license source | Finding and obligation | Inclusion recommendation |
|---|---|---|---|
| OpenMontage | [LICENSE](https://github.com/OpenMontageInc/OpenMontage/blob/2e003e65fa99a0f329478a2c1cdcf26bc481933a/LICENSE) | AGPLv3. Preserve notices and satisfy corresponding-source obligations when applicable; section 13 adds source access for users interacting remotely with modified versions. Other components/providers retain separate terms. | Reference architecture only; no copied code in permissive core |
| VideoMascot | [README](https://github.com/theGoodB0rg/VideoMascot/blob/de10f90e3d17783aae7fb397a26744d83a284557/README.md), [npm manifest](https://github.com/theGoodB0rg/VideoMascot/blob/de10f90e3d17783aae7fb397a26744d83a284557/package.json), [Python manifest](https://github.com/theGoodB0rg/VideoMascot/blob/de10f90e3d17783aae7fb397a26744d83a284557/pyproject.toml) | README says MIT; npm says ISC; no dedicated license file discovered; Python manifest has no license declaration. No clear unified grant/copyright notice established. Brand-like sample art adds separate risk. | **Blocked for copying/vendoring** pending written clarification |
| cartoonimator | [LICENSE](https://github.com/cgallic/cartoonimator/blob/12a1e8a3aafa0211cbca9b1765f5b94bda2df262/LICENSE) | MIT, copyright 2026 Connor Gallic. Retain full copyright/permission/disclaimer with substantial copied code. Kai is described as a brand mascot; do not assume trademark/identity rights. | Permissive code reference; no default Kai assets |
| Flick own code | [LICENSE](https://github.com/Lianhahaha/Flick/blob/9c7af5674a503c21c445bfd4ea7f2103cbee6a96/LICENSE), [NOTICE](https://github.com/Lianhahaha/Flick/blob/9c7af5674a503c21c445bfd4ea7f2103cbee6a96/NOTICE.md), [licensing notes](https://github.com/Lianhahaha/Flick/blob/9c7af5674a503c21c445bfd4ea7f2103cbee6a96/docs/licensing.md) | MIT own code, copyright 2026 Lianhahaha. External patches, skills, rig/compiler/art, renderer and tools have their own notices. README's “Piper MIT” refers to legacy rhasspy release downloaded by bootstrap, not modern piper1-gpl. | Reference only initially |
| Inochi Creator | [LICENSE](https://github.com/Inochi2D/inochi-creator/blob/dba60811cff224f8cc9ce367b1d9291bfa5f7640/LICENSE), [branding restriction](https://github.com/Inochi2D/inochi-creator/blob/dba60811cff224f8cc9ce367b1d9291bfa5f7640/README.md) | BSD-2-Clause code, Inochi2D Project. Preserve source notices; reproduce binary notices in accompanying materials. Official branding is separately reserved; README requests barebones third-party packages. Fonts/icons/models may have separate terms. | Optional independently installed authoring tool |
| Inochi2D SDK | [LICENSE](https://github.com/Inochi2D/inochi2d/blob/08aa172c65b2f908aa8393301ce6fa85415da4d7/LICENSE), [Pixi adapter manifest](https://github.com/Inochi2D/inochi2d/blob/08aa172c65b2f908aa8393301ce6fa85415da4d7/web/inochi2d-pixijs/package.json) | Root BSD-2-Clause, copyright Inochi2D Project/Kitsunebi Games. Web Pixi adapter declares ISC, TypeScript wrapper BSD; resolve exact component notices rather than flattening to root license. Puppet art independent. | Defer advanced integration |
| PixiJS | [LICENSE](https://github.com/pixijs/pixijs/blob/5e6694b9b23ba16d0449d3a7a2ff053d8ed9aaa5/LICENSE) | MIT, copyright Mathew Groves/Chad Engler. Preserve notices; audit selected dependencies and sample assets separately. | Optional later engine dependency |
| Remotion | [LICENSE.md](https://github.com/remotion-dev/remotion/blob/1833a70ba05511987f29338e4a4b32e6b9a64e1d/LICENSE.md) | Custom Remotion License, **not MIT**. Free eligibility includes individuals, for-profit organizations with up to 3 employees, nonprofits, and noncommercial evaluation; company license otherwise. Restriction on selling/renting/licensing one's own Remotion derivative. Per-package licenses vary. | **No core dependency without explicit business/legal approval** |
| Motion Canvas core/2d | [root LICENSE](https://github.com/motion-canvas/motion-canvas/blob/7b91435c301d530351dcf5ebb91dd139c002e405/LICENSE), [core manifest](https://github.com/motion-canvas/motion-canvas/blob/7b91435c301d530351dcf5ebb91dd139c002e405/packages/core/package.json), [2d manifest](https://github.com/motion-canvas/motion-canvas/blob/7b91435c301d530351dcf5ebb91dd139c002e405/packages/2d/package.json) | MIT, copyright 2022 motion-canvas. Retain full notice if included/copied. This finding is component-specific. | Permissive higher-level alternative |
| Motion Canvas FFmpeg exporter | [package manifest](https://github.com/motion-canvas/motion-canvas/blob/7b91435c301d530351dcf5ebb91dd139c002e405/packages/ffmpeg/package.json), [exporter source](https://github.com/motion-canvas/motion-canvas/blob/7b91435c301d530351dcf5ebb91dd139c002e405/packages/ffmpeg/server/FFmpegExporterServer.ts) | Declares **GPLv3**. Depends on bundled `ffmpeg-ffprobe-static` and fluent-ffmpeg; code sets paths to those binaries. Root MIT does not settle exporter/binary obligations. | Avoid stock exporter in baseline |
| FFmpeg source/binaries | [LICENSE.md](https://github.com/FFmpeg/FFmpeg/blob/f45a79f62997ee2ee23611a121ec67325e8a7395/LICENSE.md), [official legal page](https://ffmpeg.org/legal.html) | Baseline LGPL-2.1-or-later; `--enable-gpl`, version-3 libraries and external codecs change terms. libx264/libx265 imply GPL builds; `--enable-nonfree` can make a binary unredistributable. Codec patent issues are separate. Local `ffmpeg -L` says GPL-3.0-or-later. | Use installed external executable; distribution review before bundling |
| ComfyUI | [LICENSE](https://github.com/Comfy-Org/ComfyUI/blob/3b9177116cf537d4b31b5d09662743767dc60fa6/LICENSE), [requirements](https://github.com/Comfy-Org/ComfyUI/blob/3b9177116cf537d4b31b5d09662743767dc60fa6/requirements.txt) | GPLv3 engine. Distribution/modification obligations apply; frontend packages, custom nodes, model weights and paid API services are separate. Model download permission is not established by engine GPL. | Optional separately operated service only |
| Wan2.2 | [LICENSE.txt](https://github.com/Wan-Video/Wan2.2/blob/1ea34ff48f87168174e12956e200b1d908b1c5ff/LICENSE.txt), [README License Agreement](https://github.com/Wan-Video/Wan2.2/blob/1ea34ff48f87168174e12956e200b1d908b1c5ff/README.md#license-agreement) | Apache-2.0 code; README says repository models are Apache-2.0 and contains additional responsible-use/restriction wording. Retain license/notices, identify modifications, respect patent/trademark clauses. Exact external weight/ancillary licenses were not fully verified. | No bundled weights; not feasible baseline hardware |
| Rhubarb Lip Sync | [LICENSE.md](https://github.com/DanielSWolf/rhubarb-lip-sync/blob/9b9573cd21b253c9ba58739bbd1aa0b50b991bff/LICENSE.md) | MIT own code plus detailed permissive dependency/model notices (BSD/Boost/etc.). Keep the complete upstream notice file with redistributed binaries, not just an abbreviated MIT sentence. Upstream explicitly says generated cue data belongs to the user. | Recommended optional external CLI |
| edge-tts | [LICENSE](https://github.com/rany2/edge-tts/blob/f1c56ee5e1bf7170dad9df503a80f2d4f7585128/LICENSE), [manifest](https://github.com/rany2/edge-tts/blob/f1c56ee5e1bf7170dad9df503a80f2d4f7585128/pyproject.toml) | **LGPL-3.0-only AND MIT**. Only `src/edge_tts/srt.py` is MIT; remaining code LGPLv3. Preserve license/GPL companion text, modifications and user replacement/relinking rights where applicable. Microsoft's speech-service terms/privacy/output rights are independent and not cleared here. | Explicit opt-in online provider only |
| Piper modern engine | [COPYING](https://github.com/OHF-Voice/piper1-gpl/blob/a95d40da48580e4052988dd1cdc87e6873ec6c8c/COPYING), [setup.py](https://github.com/OHF-Voice/piper1-gpl/blob/a95d40da48580e4052988dd1cdc87e6873ec6c8c/setup.py), [voice licensing](https://github.com/OHF-Voice/piper1-gpl/blob/a95d40da48580e4052988dd1cdc87e6873ec6c8c/docs/LICENSING.md) | **GPL-3.0-or-later**, not legacy MIT Piper. Engine embeds espeak-ng and includes other noticed resources. Voices require independent provenance/model/dataset/fine-tuning-chain review. No bundled voice is approved by this report. | Optional external TTS after tool/model approval |
| OpenCut current | [LICENSE](https://github.com/OpenCut-app/OpenCut/blob/e668010778568641babef2cc40be4703ae6916d6/LICENSE) | MIT, copyright 2026 OpenCut. Preserve notice; dependencies/native media binaries and logos separate. Planned APIs/headless mode are not license or implementation guarantees. | Architecture/UI reference only |
| OpenCut classic | [LICENSE](https://github.com/OpenCut-app/opencut-classic/blob/cf5e79e919144200294fb9fed22a222592a0aeea/LICENSE) | MIT, copyright 2025–2026 OpenCut. Archived code still carries license obligations; Rust/WASM, fonts, icons and media dependencies need review. | UI reference only; no fork baseline |

## Models, characters, voices and other non-code materials

Code license ≠ blanket rights to every file, brand, person's voice, training dataset or generated result.

- **Original/user art:** track creator, source, license/contract, permission to edit and redistribute, and explicit approval. Do not reuse Kai, Monty, Inochi sample models, brick-minifigure identities, logos or upstream screenshots as our brand.
- **EAUT assets:** only owner-approved references count as approved artwork. Test fixtures and generated approximations must remain clearly labelled and separate.
- **Piper voices:** archive the actual `MODEL_CARD`, exact model revision and hash, dataset terms and complete training ancestry. Current upstream [licensing guide](https://github.com/OHF-Voice/piper1-gpl/blob/a95d40da48580e4052988dd1cdc87e6873ec6c8c/docs/LICENSING.md) specifically identifies Lessac Blizzard 2013 research/noncommercial terms; many voices have inherited ancestry. Its [commercial-use guide](https://github.com/OHF-Voice/piper1-gpl/blob/a95d40da48580e4052988dd1cdc87e6873ec6c8c/docs/COMMERCIAL_USE.md) distinguishes retrained late-2026 copies from older same-name files and says the project itself does not grant model rights. A listed dataset license alone is not a warranty of weight/output rights.
- **Flick/Spine:** Flick notes MIT rig-c gallery art, **CC BY-NC 4.0** getting-started sample art, and separate Spine official editor/runtime terms. Do not include a Spine runtime merely because a JSON skeleton format can be generated. These external upstream grants were reported by Flick, not independently exhaustively audited here.
- **Wan models:** repository-level Apache grant was verified; exact TI2V-5B/Animate-14B Hugging Face model cards could not be fetched (ECONNREFUSED). Auxiliary text/vision/pose/segmentation models, quantizations, LoRAs and third-party variants need their own approval.
- **Fonts/music/stock:** record embedding, redistribution, attribution and commercial-use rights separately. “Royalty-free” does not mean public domain or unrestricted sublicensing.
- **Voice/personality rights:** obtain permission for recordings and identity/voice use. A model license does not substitute for a speaker's consent or the service's terms.

## External process boundaries are not a compliance exemption

Calling a separately installed tool via a conventional CLI/API is a practical separation of concerns. It does **not** automatically authorize redistributing the tool, defeat derivative-work analysis, remove source obligations on a bundled binary, or grant service/model rights. Private local use, distribution and hosted modifications have different obligations. GPL permits commercial activity; the issue is compliance, not a blanket ban on commercial use.

For the current machine, research verified:

```text
ffmpeg version 9.0.2-full_build-www.gyan.dev
configuration includes: --enable-gpl --enable-version3 --enable-static
ffmpeg -L: GNU General Public License, version 3 or later
```

This installed executable was not downloaded, modified, copied into the project, or redistributed by the research task.

## Release gate

Before distributing the application:

1. Enumerate **actual** locked npm/Python/native packages, optional adapters, binaries, fonts and assets; record version/hash, source URL, license and inclusion mode.
2. Copy required license/copyright/NOTICE texts into the shipped notice bundle; this summary and links alone are not a substitute.
3. For bundled GPL/LGPL binaries or modifications, document the applicable corresponding-source/replacement/install information obligations and satisfy them.
4. Resolve VideoMascot's missing/conflicting grant and any per-package differences before including its code/assets; otherwise leave excluded.
5. Approve model cards and full ancestry, speaker/art permissions and service terms; no automatic model downloads.
6. Obtain an explicit Remotion license/use-case determination if that engine is selected. Do not infer permission from a public GitHub repository.
7. Recheck licenses at the exact release pins; upstream defaults, model names and manifests can change.

**Open issues:** distribution model undecided; exact future dependency lockfile unavailable; VideoMascot grant unresolved; no voice model approved; Wan external cards inaccessible. These are release/compliance blockers, not reasons to block implementation of an original renderer with uploaded assets/audio.

## Implemented dependency selection

The original application now uses React/React DOM (MIT), Radix icons (MIT), Vite/Vitest (MIT), TypeScript (Apache-2.0), Electron **45.5.0** (MIT plus Chromium/other notices), FastAPI (MIT), Pydantic (MIT), Uvicorn (BSD-3-Clause), Pillow (HPND), NumPy (BSD), HTTPX (BSD), Playwright (Apache-2.0), keyring (MIT), psutil (BSD) and python-multipart (Apache-2.0). Exact npm resolutions/integrities are in `package-lock.json`; direct Python requirements are pinned or bounded in `requirements.txt`.

OpenAI and Google clients and **edge-tts** are in optional `requirements-providers.txt`; no Piper/ComfyUI/Wan/Rhubarb runtime/model or upstream editor is bundled. Edge's LGPL/service caveats above still apply if installed.

Public npm registry URLs are used in the lockfile, not this machine's private package proxy. Initial Electron 39 was replaced with 45.5.0 after npm audit identified high-severity advisories. The later full npm audit returned zero known vulnerabilities; this is not a general security certification or a Python/OS audit.

The selected source license list is a register, **not a shipped full notice bundle**. Chromium binary notices, all transitive dependencies, exact distribution contents and user-provided asset/voice rights remain release gates. Application source is marked `UNLICENSED` until the owner chooses a release license.
