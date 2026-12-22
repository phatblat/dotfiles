# Standardize Conventional Docs adoption

## Issue

Conventional Docs is in use in seven fleet repos to seven different depths, and the shared skill has no released version to adopt. `wave-rider` carries a forked `groom-backlog` skill and a `backlog.just` with priority and size fields the upstream spec forbids. `dotfiles` and `phatlab` each carry a `scripts/backlog.py` that differs from upstream. `skills` and `agentic-review` have decision records but no Charter. `wt`, `ness`, `cmux-board`, `ground-control`, and `agent-commits` have not adopted it. The `CLAUDE.md` import of `AGENTS.md` is written two ways. The fleet and its exception mechanism are defined in [2026-12-20-define-the-repo-fleet-and-its-standards](./2026-12-20-define-the-repo-fleet-and-its-standards.md).

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- The convention itself is decided in `phatblat/conventional-docs`. This record decides how fleet repos adopt it, not what it says.
- `conventional-docs` has no tags. This repository vendors the skill at a recorded commit per [2026-12-09-vendor-shared-agent-skills](./2026-12-09-vendor-shared-agent-skills.md); upstream has moved since.
- The skill forbids scaffolding the artifacts into a repo that has not adopted the convention without asking, and forbids scaffolding a license or code of conduct without asking.
- The `doc` binary scaffolds artifacts and writes decision lifecycle commits. Its `status`, `check`, and `backlog` commands are unbuilt.
- The upstream spec states a Backlog item has no status, priority, assignment, claim, or date field.

## Argument

Two tiers, one pinned upstream, no forks. **Chosen.** A tool with three source files does not need a Charter, but every repo needs the files an agent reads first; and a repo that has started recording decisions should have the rest of the set so the decisions have context.

## Architectural Decision

1. **Baseline, every fleet repo:** `README.md`, `LICENSE.md`, `AGENTS.md`, and a `CLAUDE.md` whose only content is the `[@AGENTS.md](AGENTS.md)` import.
2. **Adopted, every fleet repo with at least one decision record or backlog item:** a Charter with an `## Artifacts` table, a root `.adr-dir` containing `docs/decisions`, decision records in the date-slug form, a commitlint `type-enum` extended with the event types, and `CHANGELOG.md` when the repo releases.
3. A repo adopts the convention at a released upstream version and records that version. A repo that vendors or installs the skill takes it unmodified.
4. Project-specific procedure lives in the repo's own `docs/runbooks/`, which the shared skill reads. A fleet repo does not fork a shared skill to change its behavior.
5. A repo with `docs/backlog/` mounts the upstream backlog module at `just/backlog.just` and carries no local variant of the script behind it.
6. A behavior one repo needs that the spec lacks or forbids is proposed as a decision in `phatblat/conventional-docs` first, and used in the fleet after it is accepted and released.
7. Exceptions at acceptance:
   - `dotfiles` keeps no `CHANGELOG.md`; it has no releases.
   - `wave-rider` keeps its backlog priority, size, and `next` selection until the upstream decision in clause 6 is made, and keeps a proprietary `LICENSE`.

## Consequences

Divergent repos and the change each needs:

| Repo | Change |
| --- | --- |
| `dotfiles` | Change `CLAUDE.md` to the link-form import; re-vendor the skill at the first upstream release; replace `scripts/backlog.py` with the upstream copy or record why it differs. |
| `phatlab` | Replace `scripts/backlog.py` and `just/backlog.just` with the upstream copies. |
| `wave-rider` | Change `CLAUDE.md` to the link-form import; replace the forked `groom-backlog` with the upstream skill once its differences are upstreamed or dropped. |
| `skills`, `agentic-review` | Add a Charter. `agentic-review` also needs `CHANGELOG.md`. |
| `cmt` | Baseline only until it records a decision; add `CLAUDE.md`. |
| `wt`, `ness`, `cmux-board`, `ground-control`, `agent-commits` | Baseline: add the missing `AGENTS.md` (`ness`, `agent-commits`) and `CLAUDE.md`. `ground-control`'s `docs/plans/` and `docs/superpowers/` predate the convention and are left until it adopts. |
| `conventional-docs`, `skills`, `agentic-review`, `phathub` | Add `CLAUDE.md` with the link-form import. |
| `phathub` | Confirm the numbered files in its root `decisions/` are redirect stubs to `docs/decisions/`, as the renaming procedure requires. |

Work owed in `phatblat/conventional-docs`, which gates the rows above:

- Cut a first release: resolve the npm publish step, tag, and add a version to the plugin manifest.
- Decide whether Backlog items may carry priority and size and whether `next` selection belongs in the shared module; `wave-rider`'s implementation is the candidate.
- Decide where a repo documents its local build and its CI validation, with "none" as a valid answer.
- Build `doc status` and `doc check` ahead of the bookkeeping slice, so the fleet audit can call them, and `doc backlog` so the just module no longer needs a Python script in each repo.
- Take in the `nightly-batch` and `backlog-grooming` runbook shapes from `wave-rider` and the `backlog-batch-delivery` skill from this repository, if they are to be shared.

Skill changes owed:

- `conventional-docs`: nothing here until the upstream decisions land; then re-vendor.
- `new-project` runs `doc init`, writes `.adr-dir` and the link-form `CLAUDE.md`, and records the skill configuration in an `## Agent skills` block in `AGENTS.md`; it copies no skill into the project.
- The vendored skill has no check that it matches a released upstream version; the fleet audit compares the recorded version against the latest upstream tag.

## Positions

- **Full adoption in every fleet repo.** Rejected: a Charter and Design for a single-binary tool restate its README, and the skill itself says to ask before scaffolding.
- **Keep per-repo skill forks and reconcile periodically.** Rejected: that is the current state, and the forks diverged within weeks.

## References

- [2026-12-20-define-the-repo-fleet-and-its-standards](./2026-12-20-define-the-repo-fleet-and-its-standards.md) — fleet membership, exceptions, audit.
- [2026-09-07-adopt-conventional-docs](./2026-09-07-adopt-conventional-docs.md) — this repository's adoption.
- [2026-12-09-vendor-shared-agent-skills](./2026-12-09-vendor-shared-agent-skills.md) — how the skill is vendored here.
