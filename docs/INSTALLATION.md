# Installation

## Tested environment
Windows 11, i5-14500, 16 GB RAM, UHD770, Python 3.14.5, Node 24.11.1, FFmpeg/FFprobe 9.0.2. Other OS/versions are not validated here.

1. Install Python 3.11+ and Node 22.12+ using their official distributions.
2. Install FFmpeg + FFprobe independently, then verify both are on PATH. This project does not redistribute the locally installed GPL build.
3. From repository root run:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
npm ci
.\.venv\Scripts\python -m playwright install chromium
npm run build
.\.venv\Scripts\python -m backend
```

Open `http://127.0.0.1:8765`. `scripts/setup.ps1` performs dependency installation and build, not FFmpeg installation. It downloads Python/npm packages and Chromium, **not AI models**.

## Optional providers
`python -m pip install -r requirements-providers.txt` using venv Python enables official OpenAI/Google clients and the optional online Edge adapter. Configure keys in Settings. No API credits are included by ChatGPT Plus/Gemini Pro. Ollama must be independently installed and have a user-approved model; the application never pulls one automatically.

Edge TTS is an unofficial client to an online Microsoft service, not an offline voice engine or an SLA. Verify service authorization/output rights before production use. If unavailable, import user-owned PCM WAV. Piper/Rhubarb and ComfyUI are researched but not integrated in this delivery.

## Offline baseline
After dependencies/browser are installed, fixture generation and importing/rendering user artwork + WAV require no network access. For Vietnamese voice without a configured online provider, record/import Vietnamese PCM WAV per scene.

## Workspace/secrets
`MASCOT_WORKSPACE` selects a directory before startup; default is `workspace/`. Back up its SQLite database and asset directories together while the app is stopped. Keys are in OS credential store, outside backups. Environment keys override keyring keys. `.env` is not implicitly loaded.

## Desktop
`npm run build` then `npm run desktop`. The development shell launches the venv backend and opens the local UI with sandbox/contextIsolation enabled and Node integration disabled. A distributable installer, signing, auto-update and binary/notice packaging remain pending.
