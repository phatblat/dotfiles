# Define the repo fleet and how its standards are held

## Issue

The actively developed repositories under `phatblat` and `LogDashG` share a toolchain (just, mise, GitHub Actions, Conventional Docs) but each was set up at a different time, and nothing brings an existing repo back in line once a convention moves. A December 2026 audit of 13 repos found six dimensions where the same pattern is hand-copied and has drifted: task surface, tool pins, CI gate, git hooks, release automation, and documentation set. Each dimension gets its own decision; this record defines what they share: which repos are bound, where an exception is written down, and what detects drift.

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- The shared skills that scaffold and edit repos (`new-project`, `justfile`, `conventional-docs`) are authored or vendored in this repository, so the standards they enforce are decided here.
- A rule stated only in prose does not converge existing repos: the shared harness instructions already require backend-prefixed mise tools, and ten of the thirteen audited repos, this one included, still carry bare names.
- `new-project` scaffolds once and has no update path. `wt` and `ness` were extracted from this repository, not scaffolded, so no skill ran over them at all.
- GitHub organization state for `LogDashG` is out of scope; only its active repositories are.

## Argument

Bind a named fleet to per-dimension standards, let a repo opt out only in writing in its own `AGENTS.md`, and check the whole fleet mechanically on a schedule. **Chosen.** It is the only option that touches existing repos, and it keeps an exception next to the code it excuses, where an agent working in that repo will read it.

Strengthen the skills only. **Rejected**: skills fire when an agent is asked to scaffold or edit, never when a convention changes underneath a repo that nobody is editing.

## Architectural Decision

1. The fleet is every non-archived, non-fork repository under `phatblat` or `LogDashG` that has a commit in the last 12 months and holds source code. Each fleet repo has one class:
   - **tool** — ships a versioned binary: `wt`, `ness`, `cmt`, `agentic-review`.
   - **package** — ships skills or a library: `conventional-docs` (which also ships the `doc` binary), `skills`, `agent-commits`.
   - **app** — a deployed or locally run application: `wave-rider`, `cmux-board`, `ground-control`.
   - **ops** — configuration and automation: `dotfiles`, `phatlab`, `phathub`.
2. Out of the fleet: `2ndBrain` (an Obsidian vault), `mise-dot`, `homebrew-stencil`, `gha-javascript-action`, the `phatblat` profile repo, and `LogDashG/wave-rider-infra` (empty). A repo joins the fleet when it meets clause 1.
3. Fleet membership and class are recorded in one manifest in this repository, `docs/fleet.toml`, keyed by `owner/name`.
4. A standard is a decision record in this repository whose title begins "Standardize". A fleet repo conforms to every standard that applies to its class.
5. An exception is recorded in the excepted repo's `AGENTS.md` under an `## Exceptions` heading, one bullet per exception, naming the standard's decision id and the reason. An exception that is not written there is drift.
6. The exceptions that exist when a standard is accepted are also listed in that standard's record, so the record shows what was knowingly excused at the time.
7. `scripts/fleet-audit.py`, run as `just fleet-audit`, clones or reads each manifest repo and reports, per standard, conforming, excepted, or divergent. It exits non-zero on any divergence that has no recorded exception.
8. A scheduled workflow runs the audit weekly and fails on divergence.

## Consequences

- `docs/fleet.toml`, `scripts/fleet-audit.py`, its unittest file, a `just fleet-audit` recipe, and a weekly workflow are new. The workflow needs read access to the five private fleet repos (`phatlab`, `cmux-board`, `agent-commits`, `phathub`, `wave-rider`), so it needs a token beyond `GITHUB_TOKEN`.
- Each excepted repo gains an `## Exceptions` section in `AGENTS.md`.
- `new-project` gains a final step that adds the new repo to `docs/fleet.toml`.
- No skill today covers bringing an existing repo up to standard. The audit's report is the input for that work; a `repo-conform` skill that reads the report and applies the fixes is owed once the six standards are accepted.

## Positions

- **A central exceptions register in this repository.** Rejected: an agent working in `wave-rider` does not read `dotfiles`, and would "fix" a deliberate divergence.
- **`doc check` as the fleet audit.** Rejected as the whole answer: it is unbuilt, and it covers only the documentation dimension. The audit calls it for that dimension once it exists.
- **A copier template with `copier update`.** Not chosen now: it converges file content but cannot express per-class rules or exceptions, and adds an answers file to every repo. Revisit if the audit shows the same files being hand-fixed repeatedly.

## References

- [2026-12-20-standardize-the-just-task-surface](./2026-12-20-standardize-the-just-task-surface.md) — task surface.
- [2026-12-20-standardize-mise-tool-pins](./2026-12-20-standardize-mise-tool-pins.md) — tool pins.
- [2026-12-20-standardize-the-ci-gate](./2026-12-20-standardize-the-ci-gate.md) — CI.
- [2026-12-20-standardize-git-hooks-on-hk](./2026-12-20-standardize-git-hooks-on-hk.md) — hooks.
- [2026-12-20-standardize-release-automation](./2026-12-20-standardize-release-automation.md) — releases.
- [2026-12-20-standardize-conventional-docs-adoption](./2026-12-20-standardize-conventional-docs-adoption.md) — documentation set.
