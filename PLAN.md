# Plan: 2026-12-13-remove-crush-harness-support

Decision: [2026-12-13-remove-crush-harness-support](docs/decisions/2026-12-13-remove-crush-harness-support.md)

## Steps

- [ ] Stage non-control-plane harness, registry, guard-case, and shim-test removals (`scripts/harness_paths.py`, `scripts/harness_capabilities.py`, `scripts/harness_docs.py`, `scripts/harness-sessions.py`, `docs/harness/versions.json`, `.config/crush/{crushrc,shared-harness.md}`, `.config/ness/cases/{140,141,143}`, `tests/fixtures/ness/hook_corpus/220..223`, `tests/test_ness_shims.py`, `tests/agent-harnesses.bats`).
- [ ] Stage non-control-plane tooling, CI, ignore, skill, living-doc, decision-errata, and backlog removals (`.config/mise/config.toml`, `.agentlink/config.toml`, `.agentlink/providers/crush.toml`, `.gitignore` re-includes while keeping `.config/crush/*`, `hk.pkl`, `.github/scripts/changed.sh`, `AGENTS.md`, `.agents/{harness/commands,skills}/**`, `docs/{tooling-dimensions,mcp-servers,flywheel}.md`, reciprocal updates/errata on `2026-10-12-consolidate-*`, `2026-10-12-extract-ness-*`, and `2026-12-10-clear-harness-parity-*`, and `docs/backlog/remove-crush-harness-support.md`).
- [ ] Stage and validate the human-gated control-plane bundle under `~/.local/state/ness/proposals/remove-crush/` (`policy.toml`, `agent-harnesses.py`, `rust.just`, `ness-v0.5.2/`, `checkpoint-a.sh`, and `checkpoint-b.sh`).
- [ ] Execute Human Checkpoint A: commit Antigravity read-classification fix and remove `run_crush` in `~/dev/rust/ness`, release `phatblat/ness` `v0.5.2` (verifying 3 target tarballs + `SHA256SUMS`), apply control-plane edits (`.config/ness/policy.toml`, `scripts/agent-harnesses.py`, `.config/just/rust.just`, removing `.config/crush/hooks/harness-guard.sh`) in this worktree, upgrade `~/.local/bin/ness` to `0.5.2`, and run `just generate`.
- [ ] Run verification gates, clear `PLAN.md` (`plan: done 2026-12-13-remove-crush-harness-support`) and `TODO.md` (`todo: clear`), open PR, pass review and CI, merge, and run Human Checkpoint B to prune the 6 dangling `$HOME` symlinks and apply `~/.config/ness/policy.toml`.

## Verification

- In `~/dev/rust/ness`: `cargo test --locked` and `gh release view v0.5.2 -R phatblat/ness --json assets` (confirm `aarch64-apple-darwin`, `x86_64-unknown-linux-gnu`, `aarch64-unknown-linux-gnu`, and `SHA256SUMS`).
- In this worktree:
  - `just generate && git status`
  - `python3 scripts/agent-harnesses.py validate && python3 scripts/agent-harnesses.py audit`
  - `NESS_REQUIRE_INSTALLED=1 bats tests/agent-harnesses.bats tests/ness-shims.bats`
  - `just lint && just typecheck-python && just check-spelling && just agy-plugins-check && just agentlink-check && just home-spec-check`
  - `just check`
  - `rg -i --hidden -g '!.git/' crush` (only preserved secret-path/launcher/ignore entries and historical docs/drift records remain)
- Stop conditions:
  1. Concurrent branch or open PR claiming `*remove-crush-harness-support` on `origin` (checked: none; PR `#668` already merged at `1db7873`).
  2. Any `[control_plane]` file modification attempted outside the human-executed checkpoint scripts.
  3. `phatblat/ness` `v0.5.2` release missing any of the three platform tarballs or `SHA256SUMS` before bumping `.config/just/rust.just`.
  4. `ness policy check` reporting any unexpected verdict diff beyond removing `"crush --version"` from `[shell]` `read_only` and the `140`/`141`/`143` case deltas.
  5. Unexpected dirty working-tree changes in `~/dev/dotfiles` or `~/dev/rust/ness`.

## Status

Decision `2026-12-13-remove-crush-harness-support` is proposed and accepted on `chore/remove-crush-harness-support` (based on `origin/main` at `1db7873`, after PR `#668` merged). Ready for parallel non-control-plane edits and Checkpoint A proposal staging.
