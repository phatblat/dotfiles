# Clear the harness parity audit open items

## Issue

`just harness-audit` carried nine open capability items beyond `instructions.global (antigravity)` (closed in [2026-12-10-load-shared-instructions-in-antigravity](./2026-12-10-load-shared-instructions-in-antigravity.md)): Antigravity skill/agent/hook verification, Codex custom commands and MCP dependencies, and Crush command/agent/hook support. Two Antigravity skill cells were already closed earlier, leaving live verification, upstream deprecation research, security history reconciliation, and Crush's retirement disposition to settle.

## Status

This is a proposal that is **accepted**.

## Assumptions and Constraints

- Registry facts live in `scripts/harness_capabilities.py` (agent-editable); removing Crush's generator, `ness` adapter, and policy entries touches `[control_plane]` and must be executed in a dedicated human-gated follow-up modeled after [2026-11-08-remove-cursor-and-grok-harness-support](./2026-11-08-remove-cursor-and-grok-harness-support.md).
- Every capability status change must cite primary evidence: live runtime observation, upstream source/PR at the installed CLI version, or repository commit history.
- OMP's `harness-guard.ts` remains intentionally disabled in `~/.omp/agent/config.yml` (`hooks.safety (omp)` stays `partial`), and `skills.shared (claude)` stays `partial` until confirmed in a live Claude `/skills` session.
- Commit `5574124` intentionally removed `$HOME`-wide `[mcp_servers.filesystem]` from `~/.codex/config.toml` because its write tools bypassed `hooks.json` and `sandbox_mode`, and every other harness now emits empty `mcpServers: {}`.

## Argument

Close each remaining audit item according to observed evidence and owner disposition. **Chosen.** Live Antigravity sessions verified both isolated specialist delegation (`cli-expert`) and `PreToolUse` `ness` denies, so both cells move to `aligned`. Codex intentionally deprecated and removed `~/.codex/prompts` custom slash commands in `codex-cli 0.117.0` (`openai/codex#16115`, `#15941`) in favor of `$skill`, making `commands.active (codex)` a permanent `divergent` cell. Codex and Pi MCP dependency cells move to `aligned` because commit `5574124` intentionally dropped `[mcp_servers.filesystem]` and `~/.codex/config.toml` already declares `[mcp_servers.*]` natively. Because the owner does not use Crush and wants to remove it rather than configure a provider, Crush's open command, agent, hook, and permission cells are recorded as divergences pending removal, its stale standing target is removed from `.agents/skills/harness-research/SKILL.md`, and Crush removal is queued as a dedicated follow-up work item.

Configure a Crush provider and keep maintaining Crush adapters. **Rejected:** Crush is unused and incurs ongoing generator, policy, and audit maintenance cost.

Re-add `[mcp_servers.filesystem]` to `~/.codex/config.toml` to satisfy the stale `next_action`. **Rejected:** reintroduces the unguarded `$HOME` write surface explicitly removed in commit `5574124`.

## Architectural Decision

1. Mark `agents.specialists (antigravity)` and `hooks.safety (antigravity)` as `parity="aligned"` in `scripts/harness_capabilities.py` with `runtime` evidence dated `2026-12-10` (live `cli-expert` isolated delegation probe and live `PreToolUse` `ness` denies).
2. Add divergence `codex-commands-replaced-by-skills` to `DIVERGENCES` and set `commands.active (codex)` to `parity="divergent"` citing `openai/codex#16115` (`codex-cli 0.174.0`).
3. Mark `mcp.dependencies (codex)`, `mcp.dependencies (pi)`, and `mcp.dependencies (crush)` as `parity="aligned"` documenting that no shared MCP servers are deployed after commit `5574124` removed `[mcp_servers.filesystem]` and that `~/.codex/config.toml` declares `[mcp_servers.*]` natively.
4. Record divergences `crush-no-custom-commands`, `crush-no-custom-agents`, `crush-guard-unconfigured-retiring`, and `crush-permissions-retiring` in `DIVERGENCES` and set the corresponding Crush cells to `parity="divergent"` pending Crush's full control-plane removal; queue Crush removal as a follow-up work item modeled after [2026-11-08-remove-cursor-and-grok-harness-support](./2026-11-08-remove-cursor-and-grok-harness-support.md).
5. Remove the obsolete Crush standing target from `.agents/skills/harness-research/SKILL.md` and leave `hooks.safety (omp)` and `skills.shared (claude)` unchanged as `partial`.
6. Regenerate harness docs and JSON via `just harness-generate`.

## Consequences

- All nine capability items from the harness parity audit are cleared from `just harness-audit`'s `## Open Items`.
- `docs/harness/divergence.md` records the permanent Codex custom-commands divergence and Crush's retirement-pending divergences until Crush is removed from the registry.
- Security posture from commit `5574124` is preserved instead of reintroducing `[mcp_servers.filesystem]`.
- Only intentionally deferred items (`hooks.safety (omp)`, `skills.shared (claude)`, `permissions.rules (codex)`) remain in `## Open Items`.

## Positions

- **Configure a Crush provider to run live `hooks.safety (crush)` checks.** Rejected by the owner: Crush is unused and should be removed instead.
- **Re-add `[mcp_servers.filesystem]` to `~/.codex/config.toml`.** Rejected: would revert the security fix in commit `5574124`.
- **Remove Crush from `[control_plane]` in this same change.** Rejected: Crush removal spans `scripts/agent-harnesses.py`, `scripts/harness_paths.py`, `.config/ness/policy.toml`, and `phatblat/ness`, warranting its own human-gated decision and removal PR like [2026-11-08-remove-cursor-and-grok-harness-support](./2026-11-08-remove-cursor-and-grok-harness-support.md).

## References

- [2026-12-10-load-shared-instructions-in-antigravity](./2026-12-10-load-shared-instructions-in-antigravity.md) — companion decision closing `instructions.global (antigravity)`
- [2026-11-08-remove-cursor-and-grok-harness-support](./2026-11-08-remove-cursor-and-grok-harness-support.md) — template for retiring unused harnesses
- https://github.com/openai/codex/pull/16115 — upstream removal of `~/.codex/prompts` custom slash commands

## Errata

- **2026-12-10:** Clarifying `## Assumptions and Constraints` and `## Architectural Decision` clause 3: commit `5574124` removed `[mcp_servers.filesystem]` from `~/.codex/config.toml` and no generated per-harness MCP config deploys it, while the legacy `MCP_SERVERS["filesystem"]` dict in control-plane `scripts/harness_policy.py` (used by `just harness-mcp-apply`) still awaits human-gated cleanup.
- **2026-12-10:** Reciprocal link for still-proposed [2026-10-12-consolidate-harness-parity-on-omp-and-claude-code](./2026-10-12-consolidate-harness-parity-on-omp-and-claude-code.md), which records that Crush is queued for removal under this decision.
- 2026-12-13: [2026-12-13-remove-crush-harness-support](./2026-12-13-remove-crush-harness-support.md) completes the queued Crush removal and retires the temporary `crush-*` divergences from clause 4.
