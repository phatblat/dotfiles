# Research p0 hooks capabilities

Priority: High
Size: L
Decision: none

## Problem

`scripts/harness_capabilities.py` currently leaves `202` of `270` capability cells (`45` capabilities across `6` harnesses: `claude`, `codex`, `opencode`, `pi`, `omp`, `antigravity`) in `parity="unknown"`, including `18` `p0` cells across the three core hook contract capabilities: `hooks.events`, `hooks.payload_shape`, and `hooks.block_protocol`. Because `unknown` cells carry `Evidence("none")` and no deterministic `probe`, generated parity pages under `docs/harness/hooks.md` under-report live guard contracts and cannot detect regressions on those `p0` surfaces during `just harness-check`.

## Outcome

All `18` cells (`hooks.events`, `hooks.payload_shape`, and `hooks.block_protocol` across all `6` harnesses) in `scripts/harness_capabilities.py` are researched against current CLI behavior, bundled/upstream documentation, or local adapter artifacts, assigned an explicit non-`unknown` parity verdict (`aligned`, `partial`, `divergent`, `blocked`, or `absent`) with versioned `Evidence` (and deterministic `probe` definitions where local artifacts exist), and rendered cleanly via `just harness-probe` and `just generate` with `python3 scripts/agent-harnesses.py validate` passing.

## Notes

- Split from `research-p0-unknown-harness-capabilities`.
- Run via the `$harness-research` workflow so each cell records primary `Evidence` (`probe`, `runtime`, `docs`, `source`, or `local`) stamped with the verified CLI version and date rather than bulk-copied assumptions.
- Note any permanent product-level differences in `DIVERGENCES` (never `partial` without a real `next_action`), matching `validate_registry()` invariants in `scripts/harness_capabilities.py`.
- `scripts/harness_capabilities.py` is agent-editable (split out of `[control_plane]` `scripts/agent-harnesses.py` specifically for capability research updates).
