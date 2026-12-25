# Research p0 skills capabilities

Priority: Medium
Size: M
Decision: none

## Problem

`scripts/harness_capabilities.py` currently leaves `202` of `270` capability cells (`45` capabilities across `6` harnesses: `claude`, `codex`, `opencode`, `pi`, `omp`, `antigravity`) in `parity="unknown"`, including `12` `p0` cells across two core skill contract capabilities: `skills.discovery_roots` and `skills.identity`. Because `unknown` cells carry `Evidence("none")` and no deterministic `probe`, generated parity pages under `docs/harness/skills.md` under-report live skill discovery coverage and cannot detect regressions during `just harness-check`.

## Outcome

All `12` cells (`skills.discovery_roots` and `skills.identity` across all `6` harnesses) in `scripts/harness_capabilities.py` are researched against current CLI behavior, bundled/upstream documentation, or local adapter artifacts, assigned an explicit non-`unknown` parity verdict (`aligned`, `partial`, `divergent`, `blocked`, or `absent`) with versioned `Evidence` (and deterministic `probe` definitions where local artifacts exist), and rendered cleanly via `just harness-probe` and `just generate` with `python3 scripts/agent-harnesses.py validate` passing.

## Notes

- Split from `research-p0-unknown-harness-capabilities`.
- Run via the `$harness-research` workflow so each cell records primary `Evidence` (`probe`, `runtime`, `docs`, `source`, or `local`) stamped with the verified CLI version and date rather than bulk-copied assumptions.
- Note any permanent product-level differences in `DIVERGENCES` (never `partial` without a real `next_action`), matching `validate_registry()` invariants in `scripts/harness_capabilities.py`.
- `scripts/harness_capabilities.py` is agent-editable (split out of `[control_plane]` `scripts/agent-harnesses.py` specifically for capability research updates).
