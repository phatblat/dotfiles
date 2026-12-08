# Plan: 2026-12-08-remove-inert-harness-pipelines

Decision: [docs/decisions/2026-12-08-remove-inert-harness-pipelines.md](docs/decisions/2026-12-08-remove-inert-harness-pipelines.md)

## Steps

- [ ] Remove all five tracked files under `.harness/`.
- [ ] Remove inert `.harness/` references from `AGENTS.md` and replace the `.harness/*` example in `hk.pkl`.
- [ ] Regenerate `.config/mise/conf.d/dotfiles.toml` with `just home-spec`.
- [ ] Delete `docs/backlog/remove-or-repair-the-inert-harness-pipelines.md`.
- [ ] Run local verification (`just lint`, `just home-spec-check`, `bats tests/home-spec.bats`).

## Verification

- `just lint`
- `just home-spec-check`
- `bats tests/home-spec.bats`
- `git grep '\.harness'` shows no remaining live references.

## Status

Ready to implement in `~/.worktrees/dev-dotfiles/remove-or-repair-the-inert-harness-pipelines`.
