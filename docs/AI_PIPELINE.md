# AI production pipeline

## Production vs fixtures
An explicit `demo` provider returns a labelled fixed 3-scene plan for pipeline testing. It is not an AI writer. Production providers use official OpenAI/Google APIs or a loopback Ollama endpoint. Failure propagates to the UI; no fixture substitution.

`manual` is a separate non-AI production option: each non-empty line is preserved as a scene's dialogue. Combined with imported artwork/WAV it is genuinely offline, not a fake LLM response. It does not satisfy the "AI-generated script" acceptance criterion.

Provider responses are JSON, validated against a restricted scene model. Only idle, talk, wave, point and nod presets are accepted in the first slice. No arbitrary code/tools/commands are accepted from text.

## DAG
Plan → approved project → per scene {speech → FFprobe duration → PCM energy and caption segmentation → deterministic frames → H.264/AAC} → composition → MP4/SRT/VTT/WAV → FFprobe verification.

Independent scene results are cached by content. A render request stores a snapshot to avoid race conditions with edits. Retries reuse valid completed scene files.

Speech/timing preflight finishes before animation encoding. Effective measured limits are 180 seconds/scene and 600 seconds/project; exceeding them fails with an instruction to shorten narration/split the project, never silent truncation. A workspace-wide OS lock prevents a second worker from interrupting active jobs during recovery.

## External data disclosure
AI writer: prompt, title, language and restricted action catalog. TTS: scene dialogue, chosen voice/settings. Imported mascot images remain local in the initial implementation; no vision generation is claimed. Network calls require explicit opt-in in the project/form.

## Costs
No automatic spending. No paid calls in tests. A strict token/currency budget across providers is not yet implemented: provider account billing limits remain necessary. Local mode never calls external providers.
