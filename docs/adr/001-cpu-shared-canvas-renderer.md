# ADR-001 — shared deterministic Canvas2D + external FFmpeg

Status: accepted, 2026-12-01.

## Context
Lite must run on i5/16 GB/UHD770 without a downloaded diffusion model. Preview/export must agree. Research found Remotion custom company/derivative-use restrictions, Motion Canvas MIT core but GPL stock FFmpeg exporter, and unresolved VideoMascot licensing.

## Decision
Use an original small Canvas2D renderer imported by React preview and driven by Python Playwright in Chromium for frame capture. Stream one PNG at a time into the independently installed FFmpeg CLI. No upstream editor/mascot code or artwork is copied. Current FFmpeg is GPLv3+ and is not bundled.

## Alternatives
Motion Canvas is the preferred later higher-level animation adapter. PixiJS is a possible advanced sprite/mesh renderer. Both require adaptation beyond the minimal vertical slice. Remotion needs a separate license/use-case decision. Pillow would simplify capture but duplicate browser drawing.

## Consequences
We own simple rig/timing code and must test it. Canvas is adequate for rigid layers, not mesh deformation/IK. Headless Chromium is required. Export is streamed and CPU encoded; no claim of realtime 1080p rendering or hardware acceleration.
