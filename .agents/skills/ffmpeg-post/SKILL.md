---
name: ffmpeg-post
description: Automated FFmpeg video post-processing skill for HyperFrames renders: EBU R128 loudnorm, BGM sidechain ducking, ASS/SRT subtitle burn-in, multi-aspect-ratio framing, and FFprobe verification.
---

# FFmpeg Post-Processing Skill

Use this skill whenever you need to automate post-processing on a rendered HyperFrames video (`raw.mp4`) using the system `ffmpeg` and `ffprobe` executables.

## Core Capabilities

1. **Voice Normalization (`loudnorm`)**
   - Target: `I=-16:TP=-1.5:LRA=11`, 48 kHz mono/stereo PCM or AAC.
   - **FFmpeg 9.0.2 Silence Gotcha:** Never run `loudnorm` directly on digital silence (it can turn zero samples into `-32768` PCM noise). Always inspect peak/RMS with `volumedetect` or Python `wave` first; bypass `loudnorm` if the signal is silent.

2. **BGM Mixing with Sidechain Ducking**
   - Loop BGM (`-stream_loop -1`) to match video duration.
   - Apply baseline BGM gain (e.g. `volume=0.22`) and `sidechaincompress=threshold=0.02:ratio=6:attack=20:release=250` driven by the normalized voice track so music automatically ducks when the mascot speaks.
   - Apply short fade-in (`afade=t=in:d=0.6`) and fade-out (`afade=t=out:st=<dur-1.0>:d=1.0`).

3. **Subtitle Styling & Burn-in (`.ass` / `.srt`)**
   - Generate `.ass` with clean readable typography (`PlayResX`, `PlayResY`, `Outline`, `Shadow`, bottom safe-zone `MarginV` for 9:16 TikTok/Reels vs 16:9 YouTube).
   - Burn subtitles into video using `subtitles='<escaped_path>'` filter (on Windows, escape `\` as `/` and `:` as `\:` inside the filtergraph).
   - Optionally mux soft `.srt` stream (`-c:s mov_text`).

4. **Final Encode & Verification**
   - Video: `libx264`, `-pix_fmt yuv420p`, `-preset medium`, `-crf 18`, `-movflags +faststart`.
   - Audio: `aac`, `-b:a 192k`, `-ar 48000`.
   - Reset timestamps (`-fflags +genpts`) and clamp to exact duration (`-shortest` or `-t <duration>`).
   - Verify output with `ffprobe -v error -show_format -show_streams -of json <out.mp4>` and full decode check `ffmpeg -v error -i <out.mp4> -f null -`.

## Project Implementation

In this workspace, the automated implementation lives in `pipeline/ffmpeg_post.py` and is invoked via:

```powershell
.\.venv\Scripts\python -m pipeline post --video <raw.mp4> --audio <voice.wav> [--bgm <bgm.mp3>] [--subs <subs.ass>] --out <final.mp4>
```
