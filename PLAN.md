# Clear the harness parity audit open items

Decision: [2026-12-10-clear-harness-parity-audit-open-items](docs/decisions/2026-12-10-clear-harness-parity-audit-open-items.md)

## Steps

1. Update `scripts/harness_capabilities.py`: align `agents.specialists (antigravity)`, `hooks.safety (antigravity)`, `mcp.dependencies (codex)`, `mcp.dependencies (pi)`, and `mcp.dependencies (crush)`; record divergences for `commands.active (codex)` and Crush's retirement-pending cells (`commands.active`, `agents.specialists`, `hooks.safety`, `permissions.rules`).
2. Remove the obsolete Crush standing target from `.agents/skills/harness-research/SKILL.md`.
3. File `docs/backlog/remove-crush-harness-support.md` (`Priority: Medium`) and remove `docs/backlog/clear-the-harness-parity-audit-open-items.md`.
4. Regenerate harness docs (`just harness-generate`) and verify with `just harness-audit`, `bats tests/agent-harnesses.bats`, `bats tests/python-scripts.bats`, `just typecheck-python`, `just home-spec-check`, and `just lint`.
