# Re-research stale Codex, Crush, and Pi capability cells

## Issue

Six capability cells in `scripts/harness_capabilities.py` carry parity verdicts or notes that contradict their own `surface` text or current upstream behavior:

- `permissions.rules` (`codex`) is marked `absent` beside `prefix_rule` entries in `~/.codex/rules/*.rules`, even though `.codex/rules/default.rules` already defines hand-maintained `prefix_rule(...)` rules.
- `permissions.rules` (`crush`) is marked `absent` beside `permissions allow`/`deny` in `crushrc`, even though `absent` means no such surface exists.
- `permissions.approval_modes` (`crush`) is omitted (falling back to `unknown`) despite documented interactive, `-y`/`--yolo`, and `-yy` (`sysadmin`) modes plus `option default-mode` in `crushrc`.
- `mcp.dependencies` (`crush`) is marked `absent` citing protected `~/.config/crush/crush.json` and the absence of a CLI `crush mcp` subcommand, whereas `crushrc` natively supports `mcp add <name> --type stdio|sse|http` and `mcp remove <name>`.
- `mcp.dependencies` (`pi`) is marked `aligned` with artifact `~/.pi/agent/mcp.json`, which does not exist in the repo or deployed home directory.
- `skills.shared` (`crush`), along with `.agentlink/providers/crush.toml` and generated `docs/harness/skills.md`, still states that Crush's default global skill roots exclude `~/.agents/skills`, whereas Crush `v0.105.0` includes `~/.agents/skills` and `~/.claude/skills` in its default global skill paths.

## Status

This is a proposal that is **accepted**.

## Assumptions and Constraints

- `scripts/harness_capabilities.py` defines `absent` strictly as "no such surface and we do not emulate", and `aligned` requires the shared contract to be satisfied with nothing owed.
- `scripts/harness_policy.py` is in `[control_plane]` and carries a minor stale comment mentioning `pi` on `OMP_MCP_SCHEMA`; that comment is left untouched by this decision.
- All capability claims must be backed by primary-source documentation, source permalinks pinned to release tags, or local/runtime inspection.

## Argument

Update the six capability cells in `scripts/harness_capabilities.py` and `.agentlink/providers/crush.toml` to match primary-source behavior, then regenerate the derived harness docs. **Chosen.** Leaving native surfaces marked `absent` or unconfigured MCP targets marked `aligned` with nonexistent artifacts breaks audit accuracy and hides real porting work (`harness_policy.MCP_SERVERS` and `harness_policy.bash_rules()` coverage).

Leave the cells unchanged until `harness_policy.py` renders rules and MCP servers for Codex, Crush, and Pi. **Rejected**: the registry is supposed to describe current parity accurately, including `partial` cells with actionable `next_action` entries.

## Architectural Decision

1. `permissions.rules` (`codex`): set `parity="partial"`, `mode="native"`, `artifacts=("~/.codex/rules/default.rules",)`, and local evidence pointing to `~/.codex/rules/default.rules` (`codex-cli 0.174.0`), noting that rules are hand-maintained rather than rendered from `harness_policy.py`.
2. `permissions.rules` (`crush`): set `parity="partial"`, `mode="native"`, and docs evidence pinned to `charmbracelet/crush@v0.105.0` `docs/configuration/03-permissions.md`, recording `crushrc` `permissions allow|deny|safe|block|unblock` with hook-only enforcement currently configured and `permissions block` as the shell-command blocking subcommand.
3. `permissions.approval_modes` (`crush`): add the cell with `parity="aligned"`, `mode="native"`, docs evidence pinned to `charmbracelet/crush@v0.105.0` `docs/configuration/03-permissions.md`, and resolved default `normal` (interactive prompts; `option default-mode` unset in `crushrc`).
4. `mcp.dependencies` (`crush`): set `parity="partial"`, `mode="native"`, and docs evidence pinned to `charmbracelet/crush@v0.105.0` `docs/integrations/01-mcps.md`, recording `crushrc` `mcp add`/`mcp remove` while noting that CLI `crush mcp` is not a subcommand and `crush.json` remains protected.
5. `mcp.dependencies` (`pi`): set `parity="partial"`, `mode="native"`, drop the nonexistent `~/.pi/agent/mcp.json` artifact entry, and record runtime evidence from `pi mcp --help` showing built-in `~/.pi/agent/mcp.json` support with no servers configured yet.
6. `skills.shared` (`crush`) and `.agentlink/providers/crush.toml`: update the premise so both state that Crush `v0.105.0` (`internal/config/load.go`) already includes `~/.agents/skills` and `~/.claude/skills` alongside `~/.config/crush/skills` and `~/.config/agents/skills`, and that `crushrc` keeps `option skill-path "$HOME/.agents/skills"` explicitly so discovery does not depend on the default.

## Positions

- **Record current state accurately via `partial` / `aligned` cells with pinned primary-source evidence.** Chosen.
- **Defer registry corrections until generator adapters exist for Codex, Crush, and Pi.** Rejected: leaves contradictory `absent` and bogus `aligned` rows in generated parity docs.

## Consequences

- `docs/agent-harnesses.*`, `docs/harness/permissions.md`, `docs/harness/mcp.md`, and `docs/harness/skills.md` reflect verified primary-source state for Codex, Crush, and Pi.
- `permissions.rules` (`codex`, `crush`) and `mcp.dependencies` (`crush`, `pi`) surface concrete `next_action` entries in `just harness-audit` instead of falsely reporting `absent` or `aligned`.
- `permissions.approval_modes` now has verified `aligned` coverage across all seven harnesses.
