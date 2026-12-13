# Remove Crush harness support

## Issue

This decision extends [2026-10-12-consolidate-harness-parity-on-omp-and-claude-code](./2026-10-12-consolidate-harness-parity-on-omp-and-claude-code.md) and [2026-10-12-extract-ness-to-its-own-repository](./2026-10-12-extract-ness-to-its-own-repository.md), and supersedes every Crush clause in them and the temporary Crush retirement divergences in [2026-12-10-clear-harness-parity-audit-open-items](./2026-12-10-clear-harness-parity-audit-open-items.md).

Crush has zero recorded sessions on this workstation, yet still carries an active harness and guard surface across both `dotfiles` and `phatblat/ness`:

- 3 of the 296 generated paths: `.config/crush/crushrc`, `.config/crush/shared-harness.md`, and `.config/crush/hooks/harness-guard.sh`.
- One registry column (17 explicit cells across a 315-cell, 45 × 7 capability matrix, reducing to 270 cells, 45 × 6) plus four temporary `crush-*` retirement divergences recorded in [2026-12-10-clear-harness-parity-audit-open-items](./2026-12-10-clear-harness-parity-audit-open-items.md).
- The `run_crush` hook adapter in `phatblat/ness`, 4 of the 50 hook-corpus payloads (`220`–`223`), and 2 of the 219 guard cases (`140` and `141`, plus generic control-plane case `143` currently attributed to `crush`).
- The `.agentlink/providers/crush.toml` skill provider, the `"aqua:charmbracelet/crush"` pin in `.config/mise/config.toml`, CI path filters, `hk` staging globs, and active-harness references across skills and living docs.

Empirical audit of the tree identified five scope details beyond the initial retirement summary:

- `.config/ness/policy.toml` grants `"crush --version"` under `[shell]` `read_only`; deleting that grant while keeping `"crush"` under `[shell]` `guarded` leaves `crush` purely a guarded launcher, matching how [2026-11-08-remove-cursor-and-grok-harness-support](./2026-11-08-remove-cursor-and-grok-harness-support.md) retired `grok --version`.
- `.config/ness/cases/` requires deleting Crush harness cases `140` and `141`, re-attributing generic control-plane case `143-deny-control-plane-harness-guard-config.json` from `"crush"` to `"antigravity"`, and keeping secret-path cases `071`–`073` (`"harness": "claude"`).
- Crush secret-path read-denies live in `OPENCODE_READ_DENY_PATTERNS` in `scripts/agent-harnesses.py` (`.config/opencode/opencode.jsonc`) and `Read(...)` deny rules in `.claude/settings.json` in addition to `.config/ness/policy.toml`; all three surfaces stay.
- `.gitignore` must keep `.config/crush/*` so untracked runtime files never surface in `$HOME`, deleting only the three `!.config/crush/...` re-include rules.
- `"aqua:charmbracelet/crush"` in `.config/mise/config.toml` is the sole Crush tool pin (`Brewfile`, Nix, Zed, Nushell, and Zsh carry none), while retiring `run_crush` in `phatblat/ness` `v0.5.2` adds `.config/just/rust.just` to the human-gated `[control_plane]` touch set.

## Status

This is a proposal that is **accepted**.

## Assumptions and Constraints

- OMP is the primary harness and Claude Code the second. Neither changes.
- Secret-path protections for `.config/crush/crush.json`, `.local/share/crush/crush.json`, and `.local/share/crush/crush.db` stay in `.config/ness/policy.toml` (`[protected_paths]` and cases `071`–`073`), `OPENCODE_READ_DENY_PATTERNS` in `scripts/agent-harnesses.py` (`.config/opencode/opencode.jsonc`), and `.claude/settings.json`. A retired harness can leave credential or database files on disk that agents must not read or write.
- The `[shell]` `guarded` entry `"crush"` in `.config/ness/policy.toml` stays so `crush` does not fall through to `unrecognized = "allow"`, and `.gitignore` keeps `.config/crush/*`.
- Control-plane files (`scripts/agent-harnesses.py`, `.agents/harness/generated-paths.json`, `.config/crush/hooks/harness-guard.sh`, `.config/ness/policy.toml`, `.config/just/rust.just`, and `~/dev/rust/ness/**`) are changed by human-run checkpoint scripts, never directly by an agent.
- History is not rewritten: frozen decision bodies above `## Errata`, flywheel findings, specs, `docs/mcp-servers.md` history, `docs/flywheel.md` cycle log entries, and `docs/harness/drift.jsonl` keep their Crush mentions.
- Installed `mise` Crush builds and runtime data in `~/.local/share/crush/` are left untouched on this machine.

## Argument

Remove Crush harness support, its `phatblat/ness` hook adapter (`v0.5.2`), and the `.config/mise/config.toml` CLI pin atomically in one delivery. **Chosen.** Crush has zero recorded sessions, and retiring both repositories together removes generated files, capability cells, retirement-pending divergences, hook corpus payloads, and `run_crush` in one pass with no follow-up item.

Retire Crush in `dotfiles` against `ness 0.5.1` now and defer `phatblat/ness` `run_crush` removal to a later batch. **Rejected.** Splits one logical retirement across two deliveries and leaves dead adapter code in `phatblat/ness`.

Keep Crush as a fallback-tier harness or configure a provider. **Rejected** in [2026-12-10-clear-harness-parity-audit-open-items](./2026-12-10-clear-harness-parity-audit-open-items.md): the adapter, shim, corpus, and registry cells cost upkeep for zero use.

## Architectural Decision

1. **Policy.** Remove `"crush --version"` from `[shell]` `read_only` in `.config/ness/policy.toml` while preserving the `[protected_paths]` Crush patterns and `[shell]` `guarded` `"crush"`. Delete `.config/ness/cases/140-allow-harness-crush-safe-bash.json` and `141-deny-harness-crush-dangerous-bash.json`, re-attribute `143-deny-control-plane-harness-guard-config.json` from `"crush"` to `"antigravity"`, and keep cases `071`, `072`, and `073`.
2. **ness.** In `phatblat/ness`, delete `run_crush` and its single-caller classification helpers in `src/hook.rs`, remove `--harness crush` dispatch from `src/main.rs` (leaving `claude`, `codex`, and `antigravity`), delete the Crush adapter assertion in `tests/fixture_engine.rs` while retaining the Antigravity read-tool classification fix, and publish `v0.5.2` with all three target archives and `SHA256SUMS`. In `dotfiles`, bump `ness_version` in `.config/just/rust.just` to `"0.5.2"`, delete `tests/fixtures/ness/hook_corpus/220`–`223` Crush payloads, and remove `"crush"` from `tests/test_ness_shims.py`.
3. **Generator and registry.** Remove `"crush"` from `scripts/harness_paths.py`, `HARNESS_META`, all 17 Crush cells, and all four `crush-*` `Divergence` blocks in `scripts/harness_capabilities.py`. Remove `CRUSH` and `render_crush_{config,context,guard}` from `scripts/agent-harnesses.py` while keeping `OPENCODE_READ_DENY_PATTERNS`. Drop `"crush"` from `docs/harness/versions.json`, update seven-to-six harness counts in `scripts/harness_capabilities.py`, `scripts/harness_docs.py`, `scripts/harness-sessions.py`, and `tests/agent-harnesses.bats`, delete `.config/crush/crushrc`, `.config/crush/shared-harness.md`, and `.config/crush/hooks/harness-guard.sh`, and regenerate harness outputs and `.config/mise/conf.d/dotfiles.toml`.
4. **Agentlink, CI, and ignore files.** Drop `"crush"` from `.agentlink/config.toml` and delete `.agentlink/providers/crush.toml`. Remove `crush` from `.github/scripts/changed.sh` and `.config/crush/**` from `hk.pkl`. Delete `!.config/crush/crushrc`, `!.config/crush/hooks/`, and `!.config/crush/shared-harness.md` from `.gitignore` while keeping `.config/crush/*`.
5. **Tooling, skills, and docs.** Remove `"aqua:charmbracelet/crush"` from `.config/mise/config.toml`. Remove Crush from shared commands, skills, `AGENTS.md` (updating guard counts to 217 cases and 5 shell shims), `docs/tooling-dimensions.md`, `docs/mcp-servers.md` (preserving History), and `docs/flywheel.md` (preserving existing Cycle log rows and appending a `prune` entry). Update proposed [2026-10-12-consolidate-harness-parity-on-omp-and-claude-code](./2026-10-12-consolidate-harness-parity-on-omp-and-claude-code.md) in place, append `## Errata` entries to [2026-10-12-extract-ness-to-its-own-repository](./2026-10-12-extract-ness-to-its-own-repository.md) and [2026-12-10-clear-harness-parity-audit-open-items](./2026-12-10-clear-harness-parity-audit-open-items.md), and delete the completed Crush backlog item.
6. **`$HOME`.** Prune only the six symlinks left dangling in `$HOME` (`~/.config/crush/crushrc`, `~/.config/crush/shared-harness.md`, `~/.config/crush/hooks/harness-guard.sh`, `~/.agentlink/providers/crush.toml`, `~/.config/ness/cases/140-allow-harness-crush-safe-bash.json`, and `~/.config/ness/cases/141-deny-harness-crush-dangerous-bash.json`), apply `.config/ness/policy.toml` via `ness policy apply --accept-case-changes`, restore the `~/.config/ness/policy.toml` symlink, and upgrade `~/.local/bin/ness` to `0.5.2`, leaving installed `mise` Crush versions and `~/.local/share/crush/` untouched.

## Positions

- **Keep the secret-path protections across `policy.toml`, OpenCode, and Claude Code, plus `.config/crush/*` in `.gitignore`.** Chosen: credential and local database files may remain on disk and must stay unreadable by agents and ignored in `$HOME`.
- **Drop `"crush"` from `[shell]` `guarded` with the harness.** Rejected: turns `crush` into `unrecognized = "allow"`, weakening the shell guard.
- **Ship `dotfiles` on `ness 0.5.1` and defer `phatblat/ness` adapter removal.** Rejected: leaves dead `run_crush` code in `phatblat/ness` and splits one retirement across two batches.
- **Uninstall `mise` Crush builds and delete `~/.local/share/crush/` on this machine.** Rejected by the owner: repository retirement does not require deleting local tool installs or runtime data.

## Errata

- `agents.delegation_isolation` held Crush's only explicit cell, so removing the Crush column leaves it with no `cells`: all six remaining harnesses fall back to implicit `unknown`. The capability is intentionally kept as an unresearched placeholder rather than deleted. It passes `validate` and `audit`, drops out of the table in `docs/harness/agents.md` (now a one-line bullet), and has no row in `docs/harness/porting.md` until a harness gains an explicit cell.
