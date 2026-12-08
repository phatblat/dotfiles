# Scope CI mise tool resolution

## Issue

The `Install mise and tools` step in `.github/workflows/check.yml` resolved versions for all ~155 configured tools in `.config/mise/config.toml` even when a job only installs a small subset. Commit `0cd9e9f` added `MISE_ENABLE_TOOLS` to the `lint` job, and `.github/workflows/agent-harness-parity.yml` adopted the same pattern for its `ness` job, but the `test` job in `check.yml` still lacked `MISE_ENABLE_TOOLS`.

Gaps found and revised during verification:

- Live CI run `48055080559` (2026-12-08) confirmed the asymmetry directly: `lint` (with `MISE_ENABLE_TOOLS`) spent 23s in `Install mise and tools`, while `test` (without `MISE_ENABLE_TOOLS`) spent 125s.
- `.config/mise/config.toml` now defines 155 tools (not "about 150").
- `check.yml`'s `lint` job listed bare `python` and `bun` in `MISE_ENABLE_TOOLS` and `install_args`, while `.config/mise/config.toml` specifies `"core:python"` and `"core:bun"` (explicit backend prefix per shared harness rules).

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- `jdx/mise-action` must continue running the install itself (`e381211`) so the action writes and restores its tool cache.
- Keeping `.config/mise/config.toml` as the single version source of truth avoids maintaining a duplicate CI-only mise config file.
- Every tool listed in a workflow job's `install_args` must match its `MISE_ENABLE_TOOLS` allowlist.

## Argument

Add `MISE_ENABLE_TOOLS` to `check.yml`'s `test` job matching its `install_args`, align `lint`'s `core:python` and `core:bun` backend specs with `.config/mise/config.toml`, and add a Bats parity test ensuring `MISE_ENABLE_TOOLS` and `install_args` never drift across workflows. **Chosen.** It eliminates unnecessary resolution in `test` with zero second config file and prevents future allowlist drift mechanically.

Maintain a separate CI-scoped mise config file. **Rejected**: introduces a second source of truth for tool pins that Renovate and parity checks would have to synchronize.

Install all 155 tools once and rely on caching. **Rejected**: bloats CI cache size and installs macOS-only or unrelated tools on every cache miss or Renovate bump.

## Architectural Decision

1. Set `MISE_ENABLE_TOOLS` in `.github/workflows/check.yml`'s `test` job `env:` to the comma-separated tool list matching its `install_args`.
2. Update `.github/workflows/check.yml`'s `lint` job `MISE_ENABLE_TOOLS` and `install_args` to use `core:python` and `core:bun` matching `.config/mise/config.toml`.
3. Add `tests/mise-ci-scope.bats` asserting that every `jdx/mise-action` step with `install_args` in `.github/workflows/*.yml` defines a matching `MISE_ENABLE_TOOLS` env var on its job or step.

## Positions

- **Separate CI mise config.** Rejected: duplicates tool version pins.
- **Full-toolset cached install.** Rejected: wastes cache bandwidth and breaks Linux runners on macOS-only tools.
