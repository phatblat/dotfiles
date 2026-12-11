# Load shared harness instructions in Antigravity

Decision: [2026-12-10-load-shared-instructions-in-antigravity](docs/decisions/2026-12-10-load-shared-instructions-in-antigravity.md)

## Steps

1. Add a reciprocal note to `docs/decisions/2026-10-12-consolidate-harness-parity-on-omp-and-claude-code.md`.
2. Update `scripts/harness_capabilities.py` (`instructions.global (antigravity)` -> `aligned`, `surface="rules/AGENTS.md"`, `probe=_exists(".agents/harness/adapters/antigravity/rules/AGENTS.md")`).
3. Update `tests/agent-harnesses.bats` to assert `rules/AGENTS.md` exists (`rule_count -eq 1`).
4. Regenerate harness docs via `just harness-generate`, remove `docs/backlog/load-shared-instructions-in-antigravity.md`, and verify with `agy plugin validate`, `bats tests/agent-harnesses.bats`, `just typecheck-python`, and `just lint`.
