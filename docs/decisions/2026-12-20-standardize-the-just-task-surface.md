# Standardize the just task surface

## Issue

This decision is extended by [2026-12-20-standardize-outdated-and-upgrade](./2026-12-20-standardize-outdated-and-upgrade.md).

Every fleet repo has a `justfile`, but the recipes behind the shared names differ. `check` runs only tests in `wt` and `ness`, does not exist in `phathub`, `agent-commits`, or at the root of `phatlab`, and `format-check`, `outdated`, and `upgrade` are missing from several more. An agent or CI job cannot assume `just check` means "the full gate". The fleet and its exception mechanism are defined in [2026-12-20-define-the-repo-fleet-and-its-standards](./2026-12-20-define-the-repo-fleet-and-its-standards.md).

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- The `justfile` skill is already the authority on file layout: settings header, `_default`, grouping at 10 recipes, the `outdated`/`upgrade` pair, and `clean` rules. This decision does not restate it.
- The `new-project` stack references already define `check: format-check lint test` (plus `typecheck` where the stack has one). The standard below is that composition applied to repos that were never scaffolded.
- `just` cannot import a module from a remote URL, so a shared module is a file present in each repo.

## Argument

Make the recipe names a contract, with `check` defined by what it must aggregate. **Chosen.** The names already exist in most repos; the cost is filling gaps, and it is what lets one CI template and one agent instruction work everywhere.

## Architectural Decision

1. Every fleet repo has a root `justfile` that follows the `justfile` skill.
2. `deps` and `check` are required in every fleet repo. After `just deps` on a fresh clone, every other recipe runs. `check` is the full gate and the only recipe CI needs to call.
3. `check` depends on every gate the repo's stack has: `format-check`, `lint`, `typecheck`, `test`. A repo whose language has a standard formatter or linter has `format`, `format-check`, and `lint`; `check: test` alone does not conform.
4. `outdated` and `upgrade` exist as a pair in every repo that has a `mise.toml` or a language lockfile. `clean` exists in every repo that produces build artifacts.
5. An ops repo whose gate already has another name keeps that recipe and adds `check` depending on it.
6. A shared module lives at `just/<name>.just` and is mounted from the root `justfile` with `mod`.
7. Exceptions at acceptance: `dotfiles` keeps its modules in `.config/just/`, its existing layout.

## Consequences

Divergent repos and the change each needs:

| Repo | Change |
| --- | --- |
| `wt`, `ness` | Add `rustfmt` and `clippy` to the mise Rust components; add `format`, `format-check`, `lint`, `clean`, `outdated`, `upgrade`; change `check: test` to `check: format-check lint test`. Clippy with `-D warnings` may surface findings that the same change has to fix. |
| `agentic-review` | Add `format-check`, `outdated`, `upgrade`; make `check` depend on `format-check`. |
| `ground-control` | Add `format-check`, `outdated`, `upgrade`. |
| `phathub` | Add `deps`, and `check: verify`. |
| `agent-commits` | Add `check: lint verify-consumers`. |
| `phatlab` | Add a root `check` that aggregates the module checks needing no cloud credentials. Which of `deploy check`, `factory check`, `factory lint`, and `gcp check` qualify has to be established first. |
| `wave-rider` | Move `backlog.just` to `just/backlog.just`. |

`cmt`, `cmux-board`, `conventional-docs`, and `skills` already have the required recipes.

Skill changes owed:

- `justfile`: state clause 3 in its Conventions Reference, and make "Step 2: Check for an Existing File" report missing required recipes instead of only offering renames.
- `new-project`: no template change; the stack references already conform.

## Positions

- **A shared `common.just` copied into every repo.** Rejected: the recipe bodies are stack-specific, so the shared part would be names only, which this record already fixes.

## References

- [2026-12-20-define-the-repo-fleet-and-its-standards](./2026-12-20-define-the-repo-fleet-and-its-standards.md) — fleet membership, exceptions, audit.
