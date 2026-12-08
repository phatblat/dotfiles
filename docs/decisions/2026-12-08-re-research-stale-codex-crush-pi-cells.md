# Re-research stale Codex, Crush, and Pi capability cells

Status: Accepted
Date: 2026-12-08

## Issue

Six capability cells in `scripts/harness_capabilities.py` carry parity verdicts or notes that contradict their own `surface` text or current upstream behavior:

- `permissions.rules` (`codex`) is marked `absent` beside `prefix_rule` entries in `~/.codex/rules/*.rules`, even though `.codex/rules/default.rules` already defines hand-maintained `prefix_rule(...)` rules.
- `permissions.rules` (`crush`) is marked `absent` beside `permissions allow`/`deny` in `crushrc`, even though `absent` means no such surface exists.
- `permissions.approval_modes` (`crush`) is omitted (falling back to `unknown`) despite documented interactive, `-y`/`--yolo`, and `-yy` (`sysadmin`) modes plus `option default-mode` in `crushrc`.
- `mcp.dependencies` (`crush`) is marked `absent` citing protected `~/.config/crush/crush.json` and the absence of a CLI `crush mcp` subcommand, whereas `crushrc` natively supports `mcp add <name> --type stdio|sse|http` and `mcp remove <name>`.
- `mcp.dependencies` (`pi`) is marked `aligned` with artifact `~/.pi/agent/mcp.json`, which does not exist in the repo or deployed home directory.
- `skills.shared` (`crush`), along with `.agentlink/providers/crush.toml` and generated `docs/harness/skills.md`, still states that Crush's default global skill roots exclude `~/.agents/skills`, whereas Crush `v0.105.0` includes `~/.agents/skills` and `~/.claude/skills` in its default global skill paths.

## Decision

Update the six capability cells in `scripts/harness_capabilities.py`, update `.agentlink/providers/crush.toml`, and regenerate the derived harness docs via `just harness-generate` based on primary-source verification against pinned releases and local config:

1. `permissions.rules` (`codex`): set `parity="partial"`, `mode="native"`, `artifacts=("~/.codex/rules/default.rules",)`, and local evidence pointing to `~/.codex/rules/default.rules` (`codex-cli 0.174.0`), noting that rules are hand-maintained rather than rendered from `harness_policy.py`.
2. `permissions.rules` (`crush`): set `parity="partial"`, `mode="native"`, and docs evidence pinned to `charmbracelet/crush@v0.105.0` `docs/configuration/03-permissions.md`, recording `crushrc` `permissions allow|deny|safe|block|unblock` with hook-only enforcement currently configured.
3. `permissions.approval_modes` (`crush`): add the cell with `parity="aligned"`, `mode="native"`, docs evidence pinned to `charmbracelet/crush@v0.105.0` `docs/configuration/03-permissions.md`, and resolved default `normal` (interactive prompts; `option default-mode` unset in `crushrc`).
4. `mcp.dependencies` (`crush`): set `parity="partial"`, `mode="native"`, and source evidence pinned to `charmbracelet/crush@v0.105.0` `internal/config/shellconfig_mcp_test.go`, recording `crushrc` `mcp add`/`mcp remove` while noting that CLI `crush mcp` is not a subcommand and `crush.json` remains protected.
5. `mcp.dependencies` (`pi`): set `parity="partial"`, `mode="native"`, drop the nonexistent `~/.pi/agent/mcp.json` artifact entry, and record runtime evidence from `pi mcp --help` showing built-in `~/.pi/agent/mcp.json` support with no servers configured yet.
6. `skills.shared` (`crush`) and `.agentlink/providers/crush.toml`: update the premise so both state that Crush `v0.105.0` (`internal/config/load.go`) already includes `~/.agents/skills` and `~/.claude/skills` alongside `~/.config/crush/skills` and `~/.config/agents/skills`, and that `crushrc` keeps `option skill-path "$HOME/.agents/skills"` explicitly so discovery does not depend on the default.

## Rationale

`scripts/harness_capabilities.py` defines `absent` strictly as "no such surface and we do not emulate", and `aligned` requires the shared contract to be satisfied with nothing owed. Leaving native surfaces marked `absent` or unconfigured MCP targets marked `aligned` with nonexistent artifacts breaks audit accuracy and hides real porting work (`harness_policy.MCP_SERVERS` and `harness_policy.bash_rules()` coverage). Note: `scripts/harness_policy.py` also contains a minor stale comment mentioning `pi` on `OMP_MCP_SCHEMA`; because `scripts/harness_policy.py` is in `[control_plane]`, that comment is left untouched here.

## Consequences

- `docs/agent-harnesses.*`, `docs/harness/permissions.md`, `docs/harness/mcp.md`, and `docs/harness/skills.md` reflect verified primary-source state for Codex, Crush, and Pi.
- `permissions.rules` (`codex`, `crush`) and `mcp.dependencies` (`crush`, `pi`) now surface concrete `next_action` entries in `just harness-audit` instead of falsely reporting `absent` or `aligned`.
- `permissions.approval_modes` now has verified `aligned` coverage across all seven harnesses.
