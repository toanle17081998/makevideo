# Development rules

- Read `docs/IMPLEMENTATION_STATUS.md` before extending scope.
- Keep offline fixtures clearly labelled; never silently fall back from a real provider to them.
- No external AI requests without project opt-in; no bulk model downloads.
- Do not log, return or commit provider keys.
- Render via the shared deterministic `packages/animation-engine/renderer.js`.
- Run Python tests, web typecheck/build, animation tests and media checks before claiming completion.
- Never count test artwork as an approved EAUT reference.
- Keep job snapshots immutable; cache per scene, not just per project.
- Do not execute AI-generated code or shell strings.
- Do not include AI attribution in commits or PR descriptions.
