# Load shared harness instructions in Antigravity

## Issue

This decision is a follow-up to proposed [2026-10-12-consolidate-harness-parity-on-omp-and-claude-code](./2026-10-12-consolidate-harness-parity-on-omp-and-claude-code.md), keeping Antigravity active in the user-tier generator.

The Antigravity plugin generator in `scripts/agent-harnesses.py` (`render_antigravity_rules()`) emits `.agents/harness/adapters/antigravity/rules/AGENTS.md` containing the shared harness instructions and compaction contract, and `agy plugin validate` confirms Antigravity natively discovers `rules/*.md` (`rules 1`). Live Antigravity sessions also load `~/.gemini/config/plugins/shared-agent-harness/rules/AGENTS.md` directly into `<user_rules>`. However, `instructions.global (antigravity)` in `scripts/harness_capabilities.py` remained `parity="partial"`, and `tests/agent-harnesses.bats` did not assert `rules/AGENTS.md` generation.

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- Antigravity remains active in the user-tier generator; still-proposed [2026-10-12-consolidate-harness-parity-on-omp-and-claude-code](./2026-10-12-consolidate-harness-parity-on-omp-and-claude-code.md) receives a reciprocal note recording this choice.
- `scripts/agent-harnesses.py` already renders `ANTIGRAVITY_HARNESS / "rules" / "AGENTS.md"` via `render_antigravity_rules()` (shared harness instructions plus `COMPACTION_PRESERVATION`); no control-plane change is needed.
- Reinstalling the generated adapter into `~/.gemini/config/plugins/shared-agent-harness/` uses `just agy-plugins-update`.

## Argument

Keep Antigravity active in the user-tier generator, lock down `rules/AGENTS.md` coverage in `tests/agent-harnesses.bats`, and update `instructions.global (antigravity)` in `scripts/harness_capabilities.py` to `parity="aligned"` backed by `agy plugin validate` (`rules 1`), live `<user_rules>` loading, and a deterministic `file_exists` probe on `.agents/harness/adapters/antigravity/rules/AGENTS.md`. This closes the capability gap using Antigravity's native plugin `rules/` surface without duplicating instruction sources.

## Architectural Decision

1. Keep Antigravity active in the user-tier generator and add a reciprocal note to still-proposed [2026-10-12-consolidate-harness-parity-on-omp-and-claude-code](./2026-10-12-consolidate-harness-parity-on-omp-and-claude-code.md).
2. Update `tests/agent-harnesses.bats` to assert `.agents/harness/adapters/antigravity/rules/AGENTS.md` exists (`rule_count -eq 1`) alongside `agy plugin validate`.
3. Mark `instructions.global (antigravity)` as `parity="aligned"` in `scripts/harness_capabilities.py` with `surface="rules/AGENTS.md"`, `runtime` evidence (`agy plugin validate (rules 1) + live <user_rules> load`, `2026-12-10`), and `probe=_exists(".agents/harness/adapters/antigravity/rules/AGENTS.md")`.
4. Regenerate the harness documentation pages via `just harness-generate`.

## Consequences

- `tests/agent-harnesses.bats` catches any regression that drops `rules/AGENTS.md` from the generated Antigravity plugin.
- `instructions.global (antigravity)` moves from `partial` to `aligned`, removing it from `just harness-audit`'s open items.
- Existing machines sync the generated rule file via `just agy-plugins-update`.

## Positions

- **Remove Antigravity from the user-tier generator under proposed `2026-10-12-consolidate-harness-parity-on-omp-and-claude-code`.** Rejected: Antigravity is actively used and already ships shared rules, specialist agents, and the `ness` guard hook through the generated plugin.

## References

- [2026-10-12-consolidate-harness-parity-on-omp-and-claude-code](./2026-10-12-consolidate-harness-parity-on-omp-and-claude-code.md) — still-proposed consolidation record noting Antigravity remains active here
