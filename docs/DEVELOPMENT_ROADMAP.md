# Development roadmap

| Phase | Deliverable | Completion gate |
|---|---|---|
| 0 | Machine inspection, repository/license research, ADRs | Evidence and explicit reuse decisions |
| 1 | Image → approved simple rig → script → voice → mouth cues → scenes → MP4 | Actual FFprobe-verified render + tests; EAUT acceptance separately blocked by missing input/credentials |
| 2 | Character studio and identity lock | Persistent approved poses/layers and manual edits |
| 3 | Advanced editor | Multitrack, trim/split/keyframes/undo/redo verified end-to-end |
| 4 | Hybrid generation | User-installed model-specific ComfyUI adapter + cost/hardware safeguards |
| 5 | Production | Installer, signed binaries, batch/recovery/performance tests |

## Current implementation order
1. Research and environment report.
2. Validate schemas; build generic animation sampler and renderer.
3. Generate short original fixtures and prove a real export.
4. Persist projects/jobs/assets; implement provider and TTS boundaries.
5. Add functional UI against working endpoints, not decorative screens.
6. Test schema, security, audio boundary, cache invalidation, save/load and rendered media.
7. Record exact results and blockers in `IMPLEMENTATION_STATUS.md`.

Advanced actions (walk, sit, pickup), automatic rigging and AI video are not advertised as functional until implemented and tested.
