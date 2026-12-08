# Plan: Re-research stale Codex, Crush, and Pi capability cells

Decision: [2026-12-08-re-research-stale-codex-crush-pi-cells](docs/decisions/2026-12-08-re-research-stale-codex-crush-pi-cells.md)

## Steps

1. Update the six capability cells in `scripts/harness_capabilities.py` (`permissions.rules` for `codex` and `crush`, `permissions.approval_modes` for `crush`, `mcp.dependencies` for `crush` and `pi`, and `skills.shared` for `crush`).
2. Update `.agentlink/providers/crush.toml` so its Crush default skill-root note matches `v0.105.0`.
3. Regenerate derived harness docs via `just harness-generate` and verify with `bats tests/agent-harnesses.bats`, `just typecheck-python`, and `just lint`.
4. Remove `docs/backlog/re-research-stale-codex-crush-and-pi-capability-cells.md`, open draft PR, run review, clear `PLAN.md`, and merge.
