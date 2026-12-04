# ADR-002 — measured audio, integer frames and fixture provenance

Status: accepted.

- Narration is normalized to 48 kHz mono PCM and measured, not timed by text length.
- Integer frame count is authoritative. Avoid a second naive `ceil(duration * fps)` after float division.
- Mouth energy is sampled at 50 Hz and becomes zero at the measured speech end. It is not phoneme alignment.
- Store the submitted job snapshot unchanged; put aligned durations/captions in output data.
- Scene cache includes actual normalized audio bytes, voice configuration and renderer/asset hashes.
- A cancelled job cannot transition to completed/failed; queue admission and terminal transitions are atomic.
- Test-artwork provenance cannot be cleared via update. Demo plans/audio remain labelled, including when using an uploaded character.
- Digital silence bypasses loudness normalization after PCM decode. Local FFmpeg 9.0.2 was observed converting zero PCM to -32768 under loudnorm; a regression test covers this case.
- Final assembly resets video/audio timestamps and re-encodes. This costs an encoding pass but avoids the AAC priming shift seen with direct stream-copy concat. Scene animation frames remain cached.
