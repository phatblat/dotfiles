# Research p0 instructions project file

Priority: Medium
Size: S
Decision: none

## Problem

`scripts/harness_capabilities.py` currently leaves `202` of `270` capability cells (`45` capabilities across `6` harnesses: `claude`, `codex`, `opencode`, `pi`, `omp`, `antigravity`) in `parity="unknown"`, including `6` `p0` cells for `instructions.project_file`. Because `unknown` cells carry `Evidence("none")` and no deterministic `probe`, `docs/harness/instructions.md` under-reports project-instruction loading contracts and cannot detect regressions during `just harness-check`.

## Outcome

All `6` cells (`instructions.project_file` across all `6` harnesses) in `scripts/harness_capabilities.py` are researched against current CLI behavior, bundled/upstream documentation, or local adapter artifacts, assigned an explicit non-`unknown` parity verdict (`aligned`, `partial`, `divergent`, `blocked`, or `absent`) with versioned `Evidence` (and deterministic `probe` definitions where local artifacts exist), and rendered cleanly via `just harness-probe` and `just generate` with `python3 scripts/agent-harnesses.py validate` passing.

## Notes

- Split from `research-p0-unknown-harness-capabilities`.
- Run via the `$harness-research` workflow so each cell records primary `Evidence` (`probe`, `runtime`, `docs`, `source`, or `local`) stamped with the verified CLI version and date rather than bulk-copied assumptions.
- Note any permanent product-level differences in `DIVERGENCES` (never `partial` without a real `next_action`), matching `validate_registry()` invariants in `scripts/harness_capabilities.py`.
- `scripts/harness_capabilities.py` is agent-editable (split out of `[control_plane]` `scripts/agent-harnesses.py` specifically for capability research updates).
