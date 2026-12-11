# Remove Crush harness support

Priority: Medium

## Problem

Crush is unused on this workstation, yet the repository still generates and maintains `.config/crush/crushrc`, `.config/crush/shared-harness.md`, `.config/crush/hooks/harness-guard.sh`, a full `crush` column in `scripts/harness_capabilities.py`, `crush` entries in `scripts/harness_paths.py` and `scripts/agent-harnesses.py`, and the `crush` adapter in `phatblat/ness` and `tests/fixtures/ness/hook_corpus/`.

## Outcome

Crush is retired from the harness generator, capability registry, `ness` adapter/corpus, agentlink/CI/ignore configs, and tool pins following the exact pattern of [2026-11-08-remove-cursor-and-grok-harness-support](../decisions/2026-11-08-remove-cursor-and-grok-harness-support.md), while preserving secret-path protections (`.config/crush/crush.json`, `.local/share/crush/crush.json`, `.local/share/crush/crush.db`) and `[shell] guarded` entries in `.config/ness/policy.toml`.

## Notes

- Modeled directly on [2026-11-08-remove-cursor-and-grok-harness-support](../decisions/2026-11-08-remove-cursor-and-grok-harness-support.md).
- Touches `[control_plane]` files (`scripts/agent-harnesses.py`, `.agents/harness/generated-paths.json`, `.config/ness/policy.toml`, `.config/crush/hooks/harness-guard.sh`, and `phatblat/ness`), so control-plane edits require human review and application.
- Filed when closing `clear-the-harness-parity-audit-open-items` per [2026-12-10-clear-harness-parity-audit-open-items](../decisions/2026-12-10-clear-harness-parity-audit-open-items.md).
