# Research p0 unknown harness capabilities

Priority: Unprioritized

## Problem

`scripts/harness_capabilities.py` currently leaves `205` of `270` capability cells (`45` capabilities across `6` harnesses: `claude`, `codex`, `opencode`, `pi`, `omp`, `antigravity`) in `parity="unknown"`, including `42` `p0` cells across seven core safety, instruction, skill, and MCP contracts: `instructions.project_file`, `skills.discovery_roots`, `skills.identity`, `hooks.events`, `hooks.payload_shape`, `hooks.block_protocol`, and `mcp.credential_scope`. Because `unknown` cells carry `Evidence("none")` and no deterministic `probe`, generated parity pages under `docs/harness/` under-report live guard and discovery coverage and cannot detect regressions on those `p0` surfaces during `just harness-check`.

## Outcome

Every `p0` capability cell (`42` cells across the seven `p0` capabilities above) in `scripts/harness_capabilities.py` is researched against current CLI behavior, bundled/upstream documentation, or local adapter artifacts, assigned an explicit non-`unknown` parity verdict (`aligned`, `partial`, `divergent`, `blocked`, or `absent`) with versioned `Evidence` (and deterministic `probe` definitions where local artifacts exist), and rendered cleanly via `just harness-probe` and `just generate` with `python3 scripts/agent-harnesses.py validate` passing.

## Notes

- Run via the `$harness-research` workflow so each cell records primary `Evidence` (`probe`, `runtime`, `docs`, `source`, or `local`) stamped with the verified CLI version and date rather than bulk-copied assumptions.
- Note any permanent product-level differences in `DIVERGENCES` (never `partial` without a real `next_action`), matching `validate_registry()` invariants in `scripts/harness_capabilities.py`.
- `scripts/harness_capabilities.py` is agent-editable (split out of `[control_plane]` `scripts/agent-harnesses.py` specifically for capability research updates).
