# Relocate tracked Codex source root out of `.codex/`

## Issue

Because `~/dev/dotfiles` tracks `~/.codex/` directly at `<repo>/.codex/` and `[projects."/Users/phatblat/dev/dotfiles"]` is marked `trusted`, launching Codex (`codex-cli 0.177.4`) inside `~/dev/dotfiles` or any linked `dotfiles` worktree loads the same directory tree twice: once as the user-level `$CODEX_HOME` (`~/.codex/`, symlinked to `~/dev/dotfiles/.codex/`) and once as a trusted project-local `<repo>/.codex/` configuration layer.

This double-loading produces two defects observed in `codex doctor --json` and `.codex/config.toml`:

- `codex doctor --json` reports `checks["config.load"].status = "warning"` with `"startup warning": "Ignored unsupported project-local config keys in .../.codex/config.toml: notify. If you want these settings to apply, manually set them in your user-level config.toml."` on every invocation inside `~/dev/dotfiles` or its worktrees.
- `.codex/config.toml` records 10 `[hooks.state."/Users/phatblat/dev/dotfiles/.codex/hooks.json:..."]` entries duplicating the 10 `[hooks.state."/Users/phatblat/.codex/hooks.json:..."]` user entries across `PermissionRequest`, `PostToolUse`, `PreToolUse`, `Stop`, and `UserPromptSubmit`. Per the `codex-cli 0.177.4` manual (`Hooks > Where Codex looks for hooks`), Codex combines matching hooks across user and project sources and can execute identical handlers twice per event.

Separately, inside linked `dotfiles` worktrees (`~/.worktrees/dotfiles/*`), `codex debug prompt-input` measures `86` skills (`11,065 B`) compared to `50` skills (`8,972 B`) in `~/dev/dotfiles` and `50` skills (`8,646 B`) in `/tmp`. User skill root `r0` (`~/.agents/skills/* -> ~/dev/dotfiles/.agents/skills/*`) and project worktree skill root `r6` (`<worktree>/.agents/skills/*`) resolve to different realpaths, and `codex-cli 0.177.4` deduplicates skill roots by realpath rather than skill name, injecting all `36` non-procedural repository skills twice (`~2.1 KB`).

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- `~/.codex/` must remain the deployed `$CODEX_HOME` target in `$HOME` via `mise dot` (`scripts/home_spec.py`), preserving cross-machine config parity, `scripts/mask-codex-state.sh` and `scripts/restore-codex-trust.sh` clean/smudge filters, and the `default_permissions = "workspace-hardened"` Seatbelt read-deny profile (`43` `denied-read rules` and `14` `denied-read glob rules` verified under `codex --strict-config doctor --json` in `codex-cli 0.177.4`).
- `.agents/skills/` is the canonical multi-harness skill source for all six supported harnesses and cannot move without breaking repository-local skill authoring and generator conventions. The `~2.1 KB` `r0`/`r6` worktree duplicate-skill overhead is an upstream Codex deduplication gap, not a `.codex/` layout defect.
- `scripts/agent-harnesses.py` (`AGENT_SOURCE` and `CODEX` paths) and `.agents/harness/generated-paths.json` are `[control_plane]` paths in `.config/ness/policy.toml` and require a human-applied checkpoint during execution.
- Physical relocation of `.codex/` is gated on an interactive `/hooks` check inside `~/dev/dotfiles` confirming duplicate active hook handlers before moving tracked paths.

## Argument

Relocate tracked `.codex/**` files to `.config/codex/**` in the repository and map `.config/codex/<path>` to `~/.codex/<path>` in `scripts/home_spec.py`, gated on human `/hooks` confirmation. **Chosen.** Codex auto-discovers project-local configuration and hooks only under `<repo>/.codex/`, never under `<repo>/.config/codex/`. Housing the source under `.config/codex/` matches the repository's existing `.config/<tool>/` layout without adding a new top-level directory, eliminates both the `notify` project-config warning and duplicate project `hooks.json` discovery in `~/dev/dotfiles` and all linked worktrees, and preserves `~/.codex/*` symlinks in `$HOME`.

Keep tracked files at `.codex/` and mark `~/dev/dotfiles` untrusted in `[projects]`. **Rejected.** Marking `~/dev/dotfiles` untrusted disables trusted project ergonomics and triggers interactive trust prompts without addressing linked worktrees once trusted.

Split user-only keys (`notify`, `hooks.json`) out of `.codex/` while keeping `.codex/agents/` and `.codex/config.toml` in place. **Rejected.** Splits one harness configuration across two repository roots while still double-loading `.codex/config.toml` and `[permissions.workspace-hardened]` in every `dotfiles` checkout.

Relocate `.agents/skills/` alongside `.codex/` to avoid `r0`/`r6` skill duplication in linked worktrees. **Rejected.** Breaks canonical `.agents/skills/` discovery for repositories and tools expecting the Agent Skills directory convention to save `~2.1 KB` only inside linked `dotfiles` worktrees.

## Architectural Decision

1. **Confirmation gate.** Before executing the move, run `/hooks` inside an interactive Codex session rooted at `~/dev/dotfiles` to confirm whether `codex-cli` registers both `~/.codex/hooks.json` and `~/dev/dotfiles/.codex/hooks.json` handlers simultaneously. If accepted after confirmation, execute clauses 2–5 in one coordinated branch.
2. **Source root relocation.** Move all tracked files under `.codex/` (`AGENTS.md`, `agents/*.toml`, `casper-instructions.md`, `casper.config.toml`, `casper.models.json`, `config.toml`, `hooks/**`, `hooks.json`, `keybindings.json`, `main.config.toml`, `rules/**`) to `.config/codex/`, and delete the 10 project-scoped `[hooks.state."/Users/phatblat/dev/dotfiles/.codex/hooks.json:..."]` tables from `.config/codex/config.toml`.
3. **Deploy spec remapping.** Add a source-to-target prefix remap (`RELOCATED_PREFIXES = {".config/codex": ".codex"}`) in `scripts/home_spec.py` (and corresponding reverse resolution in `scripts/home-capture.py`) so `.config/codex/<rel>` deploys as `~/.codex/<rel> -> ~/dev/dotfiles/.config/codex/<rel>` and never materializes under `~/.config/codex/`. During cutover, prune any stale `~/.codex/*` symlinks pointing at `~/dev/dotfiles/.codex/*` before running `just home-apply`.
4. **Generator, lint, filter, and test wiring.** Update repository-relative `.codex/` references to `.config/codex/` in `scripts/agent-harnesses.py` (`AGENT_SOURCE` and `CODEX`, via human `[control_plane]` apply), `scripts/agent_plugins.py`, `scripts/harness_paths.py`, `scripts/harness_capabilities.py`, `scripts/audit-ignored-config.py`, `hk.pkl` (`codex-config-sort`), `.gitattributes` (`filter=codex-config`), `.gitignore` (keeping `.codex/` ignored at repo root so local project state is never tracked accidentally), and `tests/{codex-hooks.bats,codex-trust-filter.bats,test_agent_plugins.py}` (distinguishing deployed `$HOME/.codex` from repo-root `.config/codex`).
5. **Worktree skill-deduplication boundary.** Keep `.agents/skills/` at its canonical path and treat the `36`-skill (`~2.1 KB`) `r0`/`r6` duplicate injection in linked `dotfiles` worktrees as an accepted upstream `codex-cli` realpath-deduplication caveat until Codex deduplicates discovered skills by name across user and project roots.

## Consequences

- Running Codex inside `~/dev/dotfiles` or any `~/.worktrees/dotfiles/*` worktree loads `~/.codex/config.toml` and `~/.codex/hooks.json` exactly once (from `$CODEX_HOME`), clearing `checks["config.load"]` warnings in `codex doctor --json` and preventing double hook execution.
- `$HOME` deployment remains unchanged at `~/.codex/*`, so external tools, shell wrappers (`cx`), and absolute hook commands (`/Users/phatblat/.codex/hooks/scripts/...`) require no path changes.
- Migration requires one human-gated `[control_plane]` commit updating `scripts/agent-harnesses.py` and `.agents/harness/generated-paths.json` followed by `just generate` and `just home-apply`.

## Positions

- **Relocate tracked `.codex/` to `.config/codex/` with `home_spec.py` prefix remapping to `~/.codex/`.** Chosen: eliminates project-layer auto-discovery in `dotfiles` checkouts while keeping `$CODEX_HOME` at `~/.codex/` and avoiding new top-level repository directories.
- **Leave `.codex/` at the repository root and mark `~/dev/dotfiles` untrusted.** Rejected: degrades interactive Codex sessions in `dotfiles` and fails as soon as a linked worktree is trusted.
- **Move only `hooks.json` and `notify` out of `.codex/`.** Rejected: bifurcates Codex configuration across two directories and still double-loads `config.toml`.
- **Relocate `.agents/skills/` to eliminate `r0`/`r6` duplicate skill loading in linked `dotfiles` worktrees.** Rejected: `~2.1 KB` worktree-only prompt savings does not justify breaking canonical `.agents/skills/` layout across six harnesses.
