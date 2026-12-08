# Remove inert Harness CI pipelines

## Issue

`.harness/` holds five force-tracked files defining a Harness CI pipeline (`RUNNER-SETUP.md`, `ci.yaml`, and `pipelines/{lint,nix-build,test}.yaml`) that cannot execute. Harness CI triggers on GitHub webhooks, and `gh api repos/phatblat/dotfiles/hooks` returns an empty list (`[]`). GitHub Actions (`.github/workflows/check.yml` and `.github/workflows/agent-harness-parity.yml`) has run all live CI since `.harness/` was added in `e84d8e6`. Even if revived, `.harness/ci.yaml`'s test stage checks `[ -d ~/tests ]` without remapping `HOME` to the checkout, so it prints "skipping" and exits 0 without executing any test, and lacks `mise` activation and `rush`.

Gaps found and revised during verification:

- `AGENTS.md` was already rewritten since the work was filed; both remaining mentions (`AGENTS.md` Key Directories and Testing & QA) already describe `.harness/` as inert rather than active.
- `.config/mise/conf.d/dotfiles.toml` still deploys five symlinks into `~/.harness/*` because `scripts/home_spec.py` derives the deploy spec from `git ls-files`. Removing `.harness/` requires regenerating `dotfiles.toml` via `just home-spec`.

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- GitHub Actions is the sole active CI system for this repository.
- `.config/mise/conf.d/dotfiles.toml` is generated from `git ls-files` via `just home-spec`.
- `mise dot apply` does not prune removed symlinks automatically; any existing `~/.harness/*` links on a machine can be pruned separately once deployed.

## Argument

Delete `.harness/` and every remaining reference to it across `AGENTS.md`, `hk.pkl`, and `.config/mise/conf.d/dotfiles.toml`. **Chosen.** It removes dead pipeline YAML, five unnecessary `$HOME` symlinks, and the force-tracked-inside-ignored-directory edge case noted in `hk.pkl`, at zero cost to CI coverage.

Repair `.harness/ci.yaml` (add `HOME` remap, activate `mise`, install `rush`) and configure a Harness GitHub webhook. **Rejected**: maintaining a second CI platform duplicates `.github/workflows/check.yml` with no unique coverage.

## Architectural Decision

1. Remove all five tracked files under `.harness/` (`RUNNER-SETUP.md`, `ci.yaml`, `pipelines/lint.yaml`, `pipelines/nix-build.yaml`, `pipelines/test.yaml`).
2. Remove the inert `.harness/` references from `AGENTS.md` and replace the `.harness/*` example in `hk.pkl`'s pre-commit stash comment with a generic phrasing.
3. Regenerate `.config/mise/conf.d/dotfiles.toml` via `just home-spec` so the five `~/.harness/*` symlink entries are removed.

## Positions

- **Repair `.harness/` and configure Harness webhooks.** Rejected: duplicates GitHub Actions without adding coverage.
- **Keep `.harness/` as historical reference.** Rejected: git history already preserves `e84d8e6`, and leaving force-tracked files inside a gitignored directory complicates `git stash` and pollutes `dotfiles.toml`.
