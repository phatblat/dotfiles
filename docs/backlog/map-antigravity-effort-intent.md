# Map Antigravity effort intent

Priority: Medium
Size: M

## Problem

`models.effort (antigravity)` is `partial` in `scripts/harness_capabilities.py`. Antigravity 1.6.3 exposes a native per-session `--effort` flag (`none|low|medium|high|xhigh|max`, per `agy --help`), but no shared skill or agent effort intent maps to it, so Antigravity sessions ignore the effort the other harnesses honor.

## Outcome

Shared skill/agent effort intent is rendered into Antigravity agents or settings by the generator, an artifact (generated file or live session) verifies the mapping, and the cell moves to `parity="aligned"` so it leaves `## Open Items` of `just harness-audit`.

## Notes

- Surfaced from the retired GitHub issue phatblat/dotfiles#642 (agent harness parity report).
