# Standardize git hooks on hk

## Issue

Three hook setups exist across the fleet. `dotfiles` uses hk (`hk.pkl`) for pre-commit and as its lint orchestrator. `conventional-docs`, `skills`, and `wave-rider` use husky with commitlint. The other nine repos have no hook manager, so formatting and commit-subject mistakes are first caught in CI, or not at all in the repos without a gate. The fleet and its exception mechanism are defined in [2026-12-20-define-the-repo-fleet-and-its-standards](./2026-12-20-define-the-repo-fleet-and-its-standards.md).

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- husky is installed through a `package.json` `prepare` script, so it needs a Node package manifest. `wt`, `ness`, `cmt`, and `agentic-review` have none.
- hk is a single binary pinned through mise, configured in Pkl, and documents migrations from husky and lefthook. This repository already pins it and cross-checks the `hk.pkl` Pkl version against the mise pin.
- `agent-commits` installs commitlint as a mise `npm:` tool with no `package.json`, which shows commit-subject linting does not need a Node project.
- A repo that uses Conventional Docs event commits has to extend commitlint's `type-enum`, so those repos need a commitlint config regardless of the hook manager.
- The fleet's commit vocabulary is agent-commits, which retires `chore`, `style`, and `revert`. Its type list has `release` but not the other Conventional Docs event types, so a repo on both extends it with `decision`, `deploy`, `plan`, and `todo`.
- agent-commits publishes no package; a repo carries a copy of its self-contained `commitlint.config.mjs`.

## Argument

hk in every repo, installed by `just deps`. **Chosen.** It is the only one of the two managers that works in a repo with no Node manifest, it is pinned the same way as every other tool, and it is already the manager in the repo that defines the standards.

husky everywhere. **Rejected**: adds a `package.json` and a Node runtime to four repos that have neither.

## Architectural Decision

1. Every fleet repo has an `hk.pkl` and pins hk in `mise.toml`. `just deps` installs the hooks.
2. The `pre-commit` hook runs the repo's formatters and fast linters on staged files. It does not run tests.
3. Every fleet repo carries the agent-commits `commitlint.config.mjs`, extended with the Conventional Docs event types, and runs it from hk's `commit-msg` hook with commitlint pinned as a mise `npm:` tool.
4. Hooks never replace CI: everything a hook runs is also reachable from `just check`.
5. husky, lefthook, pre-commit, and hand-written `.githooks` directories are not used in fleet repos.
6. Exceptions at acceptance: none.

## Consequences

Divergent repos and the change each needs:

| Repo | Change |
| --- | --- |
| `dotfiles` | Add the `commit-msg` hook and commitlint config; rewrite the commit guidelines in `AGENTS.md`, which list `chore:` and `style:`. |
| `conventional-docs`, `skills` | Port `.husky/commit-msg` and the pre-commit `just lint` to `hk.pkl`; remove husky and the `prepare` script; replace the `config-conventional` commitlint config with the agent-commits one. `conventional-docs`'s published `type-enum` guidance changes with it. |
| `wave-rider` | Port `commit-msg` and the Git LFS `pre-push` hook to `hk.pkl`; remove husky. |
| `agent-commits` | Replace its `install-hooks` recipe with hk. |
| `wt`, `ness`, `cmt`, `cmux-board`, `agentic-review`, `ground-control`, `phathub`, `phatlab` | Add `hk.pkl` with a pre-commit step for the repo's formatter; add hk to `mise.toml` and `hk install` to `deps`. |

Other work:

- Confirm hk's `commit-msg` and `pre-push` hooks cover what the husky scripts do before removing husky from `wave-rider`; its `pre-push` guards Git LFS uploads.
- Each repo's `hk.pkl` pins a Pkl package version that must equal the mise hk pin. This repository enforces that with `scripts/check-hk-version.sh`; the fleet audit checks it elsewhere.
- A pre-commit hook can rewrite staged files, so committed content can differ from the reviewed diff. The shared harness instructions already tell agents to check the result after committing.

Skill changes owed:

- `new-project` writes `hk.pkl`, pins hk and commitlint, fetches the agent-commits config, and adds `hk install --mise` to `deps` in every stack reference.
- `git-commit` stays vocabulary-neutral on purpose: it is also used where plain Conventional Commits apply. The repo's commitlint config is the authority.
- agent-commits has no release, so every repo's config copy is unversioned. Publishing it, or having the fleet audit compare copies against upstream, is owed.

## Positions

- **No local hooks; rely on CI.** Rejected: it is today's state in nine repos, and CI in several of them does not check formatting either.
- **lefthook.** Rejected: a second manager with no advantage over the one already in use.

## References

- [2026-12-20-define-the-repo-fleet-and-its-standards](./2026-12-20-define-the-repo-fleet-and-its-standards.md) — fleet membership, exceptions, audit.
- [hk: migrating from husky and lint-staged](https://hk.jdx.dev/migrate-husky.html) — hook and option mapping.
