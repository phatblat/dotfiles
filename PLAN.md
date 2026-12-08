# Plan: 2026-12-08-prune-removed-files-on-agy-adapter-reinstall

Decision: [docs/decisions/2026-12-08-prune-removed-files-on-agy-adapter-reinstall.md](docs/decisions/2026-12-08-prune-removed-files-on-agy-adapter-reinstall.md)

## Steps

- [ ] Add `prune_stale(adapter, installed)` to `scripts/agy-plugins.py` and call it after `agy plugin install` succeeds in `cmd_install()`.
- [ ] Extend `adapter_drift()` in `scripts/agy-plugins.py` to catch extra empty directories not in `ADAPTER`.
- [ ] Fix inaccurate idempotency comments in `scripts/agy-plugins.py` and `.config/just/agents.just`.
- [ ] Add unit tests in `tests/test_agy_plugins.py` covering stale file/dir pruning, failed install no-op, and empty-dir drift detection.
- [ ] Delete `docs/backlog/prune-removed-skills-when-reinstalling-the-agy-adapter.md`.
- [ ] Verify with `bats tests/python-scripts.bats`, `just lint`, `just typecheck-python`, and live `just agy-plugins-update` + `diff -rq`.

## Verification

- `just lint`
- `just typecheck-python`
- `bats tests/python-scripts.bats`
- `diff -rq .agents/harness/adapters/antigravity ~/.gemini/config/plugins/shared-agent-harness` prints nothing after `just agy-plugins-update`.

## Status

Ready to implement in `~/.worktrees/dev-dotfiles/prune-removed-skills-when-reinstalling-the-agy-adapter`.
