# Plan: 2026-12-08-run-fail-fast-bats-tests-in-parallel

Decision: [docs/decisions/2026-12-08-run-fail-fast-bats-tests-in-parallel.md](docs/decisions/2026-12-08-run-fail-fast-bats-tests-in-parallel.md)

## Steps

- [ ] Add executable `scripts/bats-rush-parallel` translating GNU parallel `--halt <arg>` / `--halt=<arg>` into `rush --stop-on-error`.
- [ ] Update `justfile`'s `test` recipe `abort)` branch to run in parallel using `--parallel-binary-name {{ justfile_directory() }}/scripts/bats-rush-parallel`.
- [ ] Update `justfile` doc comment and `AGENTS.md` to document `just test abort` as parallel fail-fast.
- [ ] Add `tests/bats-rush-parallel.bats` verifying flag translation and early abort on real `bats --abort --jobs 2`.
- [ ] Run `just home-spec` and delete `docs/backlog/run-fail-fast-bats-tests-in-parallel.md`.
- [ ] Verify with `just lint`, `just home-spec-check`, and `bats tests/bats-rush-parallel.bats`.

## Verification

- `just lint`
- `just home-spec-check`
- `bats tests/bats-rush-parallel.bats`

## Status

Ready to implement in `~/.worktrees/dev-dotfiles/run-fail-fast-bats-tests-in-parallel`.
