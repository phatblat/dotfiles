# Plan: 2026-12-08-fix-nixtest-smoke-test-skip-guard

Decision: [docs/decisions/2026-12-08-fix-nixtest-smoke-test-skip-guard.md](docs/decisions/2026-12-08-fix-nixtest-smoke-test-skip-guard.md)

## Steps

- [ ] Replace bash `command -v nix-instantiate` guard in `tests/nu-wave1-tools.bats` with a `nu --no-config-file` probe.
- [ ] Preserve caller `$HOME` before remapping `HOME` in `justfile`'s `test` recipe so `${orig_home}/.nix-profile/bin` is appended accurately.
- [ ] Add regression test coverage in `tests/nu-wave1-tools.bats` using a synthetic `PATH`.
- [ ] Delete `docs/backlog/fix-the-nixtest-smoke-test-skip-guard.md`.
- [ ] Run `just lint` and `bats tests/nu-wave1-tools.bats`.

## Verification

- `just lint`
- `bats tests/nu-wave1-tools.bats`

## Status

Ready to implement in `~/.worktrees/dev-dotfiles/fix-the-nixtest-smoke-test-skip-guard`.
