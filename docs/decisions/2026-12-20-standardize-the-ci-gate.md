# Standardize the CI gate

## Issue

Eight fleet repos run `just check` in CI through `jdx/mise-action`; the rest each do something else. `ground-control` installs toolchains with floating-tag actions and calls cargo and npm directly, `wave-rider` runs moon tasks, `phatlab` runs per-area checks with no top-level `permissions`, `phathub` and `agent-commits` have no gate at all, and `agentic-review`, `phatlab`, `phathub`, and `ground-control` reference actions by tag instead of commit SHA. What passes locally and what passes in CI can differ. The fleet and its exception mechanism are defined in [2026-12-20-define-the-repo-fleet-and-its-standards](./2026-12-20-define-the-repo-fleet-and-its-standards.md).

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- `new-project` already ships a `ci.yml` template: push to `main`, pull requests, manual dispatch, `permissions: contents: read`, a job timeout, SHA-pinned `actions/checkout` and `jdx/mise-action`, then `just deps` and `just check`.
- `check` is the full gate, per [2026-12-20-standardize-the-just-task-surface](./2026-12-20-standardize-the-just-task-surface.md).
- Action digests are kept current by the shared Renovate preset in [2026-12-20-standardize-mise-tool-pins](./2026-12-20-standardize-mise-tool-pins.md).
- Self-hosted ARC runners (`arc-ubuntu-24.04-arm64`) exist and already serve `dotfiles`, `agentic-review`, `phatlab`, and `wave-rider`. `agentic-review` routes fork pull requests to a GitHub-hosted runner instead.

## Argument

Make the `new-project` template the standard for every repo, and state the runner rule it leaves open. **Chosen.** The template is already what the majority runs; the divergent repos predate it or were never scaffolded.

## Architectural Decision

1. Every fleet repo has `.github/workflows/ci.yml`, named `CI`, triggered on push to `main`, `pull_request`, and `workflow_dispatch`.
2. The gate job's only build steps are `just deps` and `just check`, after `actions/checkout` and `jdx/mise-action`. CI installs no toolchain by another action and runs no command that is not a recipe.
3. Every workflow in a fleet repo, not only `ci.yml`, declares top-level `permissions` and grants more per job; every job sets `timeout-minutes`; every third-party action is referenced by full commit SHA with a version comment.
4. Runner labels are explicit images (`ubuntu-24.04`, `macos-15`), never `-latest`.
5. Public repos run on GitHub-hosted runners. Private repos run on `arc-ubuntu-24.04-arm64`. A job that can be triggered by a fork pull request never runs on a self-hosted runner.
6. Exceptions at acceptance:
   - `dotfiles` splits the gate into lint and test jobs across Linux and macOS runners.
   - `wave-rider` runs moon tasks in CI for affected-project caching, on the condition that `just check` runs the same tasks locally.
   - `phatlab` gates by area (`deploy`, `factory`, `gcp`) with path filters, in addition to the root gate.

## Consequences

Divergent repos and the change each needs:

| Repo | Change |
| --- | --- |
| `ground-control` | Replace `dtolnay/rust-toolchain`, `actions/setup-node`, and `Swatinem/rust-cache` with `jdx/mise-action`; run `just deps` and `just check`; pin by SHA. Depends on its `mise.toml` existing. |
| `phathub` | Add `ci.yml`; pin `actions/checkout` and `actions/github-script` by SHA in the three existing workflows. |
| `agent-commits` | Add `ci.yml`. |
| `agentic-review` | Pin all actions by SHA; drop `actions/setup-go` in favor of the mise-pinned Go, unless a step needs its cache. |
| `phatlab` | Add top-level `permissions` to all seven workflows; pin all actions by SHA; add the root gate. |
| `wave-rider` | Confirm `just check` and the moon CI tasks cover the same gates, or record the gap. |
| `cmt`, `cmux-board`, `conventional-docs`, `skills` | Replace `ubuntu-latest` with an explicit image. `cmux-board` is private and moves to the ARC runner. |
| `wt`, `ness` | Add the `just deps` step. |

Private repos moving to ARC have to be added to the ARC App installation list in `phatlab` (`config/arc/repos.conf`).

Skill changes owed:

- `new-project`: change the template's `runs-on: ubuntu-latest` to an explicit image, and choose the runner from the repo's visibility.
- `ci-fix` and `gha-checks` are reactive and need no change.

## Positions

- **One reusable gate workflow called by every repo.** Rejected for the gate: the per-repo file is about fifteen lines, Renovate keeps its digests current, and a reusable workflow adds a cross-repo dependency to every pull request. It is used for releases, where the shared body is much larger.

## References

- [2026-12-20-define-the-repo-fleet-and-its-standards](./2026-12-20-define-the-repo-fleet-and-its-standards.md) — fleet membership, exceptions, audit.
