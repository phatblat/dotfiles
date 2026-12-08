# Run fail-fast bats tests in parallel

## Issue

`just test abort` runs the entire Bats suite serially (`justfile` `test` recipe) because `bats --abort --jobs N` appends `--halt now,fail=1` to the parallel runner, and `--parallel-binary-name rush` rejects `--halt` with `unknown flag: --halt`. Consequently, a fail-fast run pays the full serial runtime instead of running files in parallel and stopping at the first failure.

Gaps found and revised during verification:

- Empirical inspection of `bats-core` 1.14.0 (`libexec/bats-core/bats-exec-suite`) and `rush` 0.11.1 (`rush --help`) shows `bats` accepts an executable path for `--parallel-binary-name` and passes `--keep-order --jobs <N> --halt now,fail=1 -- ...`, while `rush` already natively supports `--keep-order`, `--jobs`, `--stop-on-error` (`-e`), and `--propagate-exit-status`.
- Installing Homebrew's GNU `parallel` formula directly conflicts with `moreutils` (`Brewfile` installs `moreutils`, which owns `/opt/homebrew/bin/parallel`), and `.github/workflows/check.yml` installs `aqua:shenwei356/rush` rather than GNU `parallel`.
- `AGENTS.md` currently documents `just test abort` as serial in two places (Development Commands and Testing & QA) and must be updated alongside `justfile`.

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- Tests within a single `.bats` file share fixtures and must keep `--no-parallelize-within-files`.
- `aqua:shenwei356/rush` is already pinned in `.config/mise/config.toml` and installed in CI (`.github/workflows/check.yml`).
- Any new tracked executable under `scripts/` must pass `hk` shell checks (`shellcheck`, `shfmt`, `shellharden`) and update `.config/mise/conf.d/dotfiles.toml` via `just home-spec`.

## Argument

Add a small bash wrapper `scripts/bats-rush-parallel` that translates GNU `parallel`'s `--halt <arg>` / `--halt=<arg>` flag into `rush`'s `--stop-on-error` before `--` and `exec`s `rush`, and pass it via `--parallel-binary-name` in `justfile`'s `abort)` branch. **Chosen.** It delivers parallel fail-fast with zero Homebrew `moreutils` collision, works identically in local checkouts and macOS CI using the already-pinned `rush` binary, and keeps `bats-core` unpatched.

Install Homebrew GNU `parallel` and `brew link --overwrite parallel`. **Rejected**: breaks `moreutils`'s `/opt/homebrew/bin/parallel` binary ownership and requires adding GNU `parallel` to CI as well as `Brewfile`.

Keep `just test abort` serial. **Rejected**: leaves fail-fast paying the full serial suite cost when `rush` already supports `--stop-on-error`.

## Architectural Decision

1. Add executable `scripts/bats-rush-parallel` (bash, `set -euo pipefail`) that forwards all arguments before `--` to `rush`, translating `--halt <value>` and `--halt=<value>` into `--stop-on-error`, and forwarding `--` and all remaining arguments verbatim.
2. Update `justfile`'s `test` recipe `abort)` branch to run `bats --print-output-on-failure --abort --jobs "$jobs" --no-parallelize-within-files --parallel-binary-name {{ justfile_directory() }}/scripts/bats-rush-parallel {{ justfile_directory() }}/tests/` (sharing the `jobs` calculation with `parallel)`).
3. Update `justfile`'s doc comment and `AGENTS.md` to document `just test abort` as parallel fail-fast.
4. Add `tests/bats-rush-parallel.bats` verifying flag translation and a real `bats --abort --jobs 2 --parallel-binary-name ...` run that stops early on failure with a non-zero exit code.
5. Regenerate `.config/mise/conf.d/dotfiles.toml` via `just home-spec`.

## Positions

- **Install GNU `parallel` via Homebrew.** Rejected: conflicts with `moreutils` in `Brewfile` and adds an extra CI dependency.
- **Keep `just test abort` serial and only document it.** Rejected by owner in favor of true parallel fail-fast execution.
