# Fix the nixtest smoke test skip guard

## Issue

`tests/nu-wave1-tools.bats` runs `nixtest: smoke — runs nix-instantiate and exits 0`, which guards execution with bash's `command -v nix-instantiate` before running `nixtest` (`.config/nushell/autoload/nixtest.nu`, calling `^nix-instantiate`) inside `nu --no-config-file`. When bash resolves `nix-instantiate` differently from `nu --no-config-file`, the test fails with ``Command `nix-instantiate` not found`` instead of skipping.

Gaps found and revised during verification:

- `justfile` (`test` recipe) remaps `HOME` to `{{ justfile_directory() }}` before appending `${HOME}/.nix-profile/bin` to `PATH`, so the appended path points at `<checkout>/.nix-profile/bin` instead of the caller's `~/.nix-profile/bin`.
- Checking executable availability directly via `nu --no-config-file` guarantees the skip guard and the test body use identical resolution.

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- `tests/nu-wave1-tools.bats` invokes Nushell with `nu --no-config-file` by design so autoload functions are tested in isolation from user config.
- `just test` remaps `HOME` to the checkout so dotfiles tests read repo configs rather than the real home directory.

## Argument

Check `nix-instantiate` availability inside `nu --no-config-file` for the skip guard and capture the original user `$HOME` before remapping `HOME` in `justfile`'s `test` recipe. **Chosen.** The guard and the command under test share the exact same Nushell process environment, and real `~/.nix-profile/bin` is preserved when present.

Pass an absolute path discovered by bash into `nixtest.nu`. **Rejected**: changes the production function signature or requires an environment hook just for a smoke test, and still leaves the `justfile` `HOME` ordering bug intact.

## Architectural Decision

1. Replace the bash `command -v nix-instantiate` skip guard in `tests/nu-wave1-tools.bats` with a `nu --no-config-file` probe (`which nix-instantiate | is-empty`), skipping when `nu` cannot resolve `nix-instantiate`.
2. In `justfile`'s `test` recipe, save `orig_home="$HOME"` before exporting `HOME="{{ justfile_directory() }}"`, and append `/nix/var/nix/profiles/default/bin` and `${orig_home}/.nix-profile/bin` to `PATH` when present.
3. Add a regression test in `tests/nu-wave1-tools.bats` verifying `nixtest` succeeds when `nu --no-config-file` resolves `nix-instantiate` on `PATH` and that the `nu` availability probe returns non-zero when it is absent.

## Positions

- **Skip via bash `command -v` and load user `env.nu` in the test.** Rejected: breaks the `--no-config-file` isolation shared by all `tests/nu-*.bats` tests.
- **Inject a binary path override into `nixtest.nu`.** Rejected: unnecessary production surface for a smoke test.
