# Mascot AI Studio — Product requirements

## Goal
A local-first Windows creative application that turns an approved mascot and Vietnamese brief into editable animated scenes and real MP4 video. Core animation must run without a discrete GPU, Docker or model downloads.

## First delivery boundary
Implement a functional Lite vertical slice before advanced timeline UI:
- Raster image import with originals retained; explicit manual rig calibration rather than claiming automatic segmentation.
- Generic layered character data, parent/pivot transforms, idle/talk/blink/wave/point presets.
- Provider-driven structured scripts (OpenAI, Gemini, Ollama); separate, visibly labelled offline fixture mode.
- Vietnamese/English/German speech through configured TTS, or imported WAV; measured audio timing and energy-based mouth movement.
- Deterministic shared preview/export renderer; procedural backgrounds, caption cues, scene transitions.
- SQLite projects/history/jobs; scene-level content-addressed render cache, failure/cancel/retry.
- React desktop-style editor, secure settings, Electron development shell.
- MP4, subtitles and audio output; FFprobe and automated verification.

## Acceptance gate
The requested EAUT acceptance test requires the user's original EAUT image, approved facial/layer calibration, an actual configured AI provider and Vietnamese narration. Synthetic images, fixed scripts and test sounds MUST NOT count as passing this gate.

## Constraints
No API subscription assumptions. No scraping ChatGPT/Gemini sessions. No arbitrary AI code or shell execution. No automatic large downloads. External provider calls require a visible opt-in. Never silently substitute a fixture for a failed provider.

## Deferred, not disguised as delivered
PSD/SVG ingestion, automatic layer extraction, full skeletal IK/mesh deformation, multi-character video composition, production installer, full multitrack editing, model-specific ComfyUI workflows, generative turnarounds, advanced effects, GPU encoder selection and granular lip phonemes.

## Defaults and assumptions
Vietnamese UI, 1080×1920 / 30 fps project defaults; 360×640 fixtures for fast tests; workspace inside this repository unless `MASCOT_WORKSPACE` overrides it. No EAUT reference was supplied at bootstrap. The sample robot is original test artwork, not an approved EAUT mascot.
