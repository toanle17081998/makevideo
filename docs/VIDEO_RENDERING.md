# Video rendering

CPU-first shared Canvas → PNG frames via headless Chromium → FFmpeg image pipe → H.264 yuv420p + AAC → concat → normal MP4.

Final assembly resets timestamps and re-encodes to avoid the observed AAC priming offset of stream-copy concat. The cached scene animation is not recalculated.

Scene durations are extended, never narration truncated, when speech exceeds requested timing. Frame-aligned duration is the public effective duration. Captions split dialogue into readable groups and distribute them over actual measured speech; this is estimated timing, not word-level forced alignment.

Fade-through-background transitions are drawn inside each scene, avoiding hidden timeline overlaps. Every output scene is independently cached. A scene-only job writes one scene output and does not invalidate unrelated scenes.

Export must be checked with `ffprobe` for video/audio streams, codecs, resolution, fps and duration, and decoded with `ffmpeg -f null` for integrity. CPU encoding is baseline; hardware encode and automatic GPU fallback are deferred rather than faked.

Supported delivery for the initial slice: MP4 + SRT + VTT + mixed WAV. Transparent WebM, GIF and image sequence export UI are future work.
