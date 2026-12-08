# Plan: 2026-12-08-scope-ci-mise-tool-resolution

Decision: [docs/decisions/2026-12-08-scope-ci-mise-tool-resolution.md](docs/decisions/2026-12-08-scope-ci-mise-tool-resolution.md)

## Steps

- [ ] Add `MISE_ENABLE_TOOLS` to `.github/workflows/check.yml`'s `test` job matching its `install_args`.
- [ ] Align `core:python` and `core:bun` in `.github/workflows/check.yml`'s `lint` job `MISE_ENABLE_TOOLS` and `install_args`.
- [ ] Add `tests/mise-ci-scope.bats` checking parity between `MISE_ENABLE_TOOLS` and `install_args` across `.github/workflows/*.yml`.
- [ ] Delete `docs/backlog/scope-ci-mise-tool-resolution.md`.
- [ ] Verify locally (`just lint`, `bats tests/mise-ci-scope.bats`) and confirm live CI `test` job timing drops on the PR.

## Verification

- `just lint`
- `bats tests/mise-ci-scope.bats`
- Live `check.yml` `test` job `Install mise and tools` duration drops from ~125s.

## Status

Ready to implement in `~/.worktrees/dev-dotfiles/scope-ci-mise-tool-resolution`.
