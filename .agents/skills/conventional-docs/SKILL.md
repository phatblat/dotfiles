---
name: conventional-docs
description: Manage Conventional Docs (Charter, Design, Decisions/ADRs, Roadmap, Backlog, PLAN.md, TODO.md, Events, CHANGELOG, CONTRIBUTING.md) and decision:, plan:, todo:, release:, or deploy: commits.
license: MIT
---

# Conventional Docs

Conventional Docs is a predictable shape for a repository's documentation set —
the same set of files, at the same paths, with the same lifetimes, in every
project — so a human or an agent can walk into any repo cold and know where to
look. Full rationale and rendered tables:
[phatblat/conventional-docs](https://github.com/phatblat/conventional-docs).

## When to use this skill

Use it when creating or editing a `CHARTER.md`, `DESIGN.md`, `docs/decisions/`,
`ROADMAP.md`, `docs/backlog/`, or `EVENTS.md` (or their graduated `docs/`
forms), or a `PLAN.md` or `TODO.md`; when deciding whether a change needs a
Decision or a Plan; when a change is user-facing and needs a changelog line;
when writing a `decision:`, `plan:`, `todo:`, `release:`, or `deploy:`
commit; or when a root document has outgrown a single file and needs to
graduate into `docs/`.

Do not use it for user-facing documentation — tutorials, how-tos, and
reference docs belong to [Diátaxis](https://diataxis.fr/), not this
convention. Do not scaffold these artifacts into a repository that has not
adopted Conventional Docs; ask first.

## Orient before writing

1. Look for root `CHARTER.md`, `DESIGN.md`, `ROADMAP.md`, `PLAN.md`,
   `TODO.md`, and `EVENTS.md`.
2. Look for the graduated forms under `docs/` (`docs/charter.md`,
   `docs/design.md`, `docs/decisions/`, `docs/roadmap.md`, `docs/backlog/`,
   `docs/events.md`, `docs/runbooks/`, `docs/incidents/`); `PLAN.md` and
   `TODO.md` have no graduated form.
3. When a Charter exists, its `## Artifacts` table is authoritative for where
   each document lives; trust it over guessing.
4. When `PLAN.md` exists, read it first — it is the cold-start handoff for
   the current branch, and names the decision it implements. When `TODO.md`
   exists, read it next: it is where the last session left off.
5. When none of these exist, the repo has not adopted the convention: say so
   and ask before creating artifacts.

## Artifacts

| Artifact  | Small repo   | Graduated                           | Lifetime              | Answers                                            |
| --------- | ------------ | ----------------------------------- | --------------------- | -------------------------------------------------- |
| Charter   | `CHARTER.md` | `docs/charter.md`                   | project               | why it exists, goals, route                        |
| Design    | `DESIGN.md`  | `docs/design.md`                    | living                | what the system is and does _now_                  |
| Decisions | —            | `docs/decisions/YYYY-MM-DD-slug.md` | append-only           | what changed, why, what it cost                    |
| Roadmap   | `ROADMAP.md` | `docs/roadmap.md`                   | living                | what's next, in order                              |
| Backlog   | —            | `docs/backlog/<slug>.md`            | until done            | what one queued item is, in full                   |
| Plan      | `PLAN.md`    | —                                   | one branch / worktree | exact steps for the current decision               |
| Events    | `EVENTS.md`  | `docs/events.md`                    | living                | which lifecycle events the repo's commits announce |
| Runbooks  | —            | `docs/runbooks/<trigger>.md`        | living                | what to do when _x_ fires                          |
| Incidents | —            | `docs/incidents/YYYY-MM-DD-slug.md` | append-only           | what broke, what we learned                        |
| Todo      | `TODO.md`    | —                                   | one branch / worktree | where the work left off                            |

_Events is proposed, not settled: the vocabulary is in use, but `EVENTS.md`
as its home is still under review._

A _proposed_ decision is the spec. Once accepted it is frozen; changing your
mind is a new decision that supersedes it. The Plan is written from an
accepted decision, committed for backup and handoff, and deleted before
merge.

## Thresholds

A PR over ~100 lines, or one that changes behavior, an interface, or a
dependency, needs a Decision. Work spanning more than one session, or handed
to another agent, needs a Plan. File a Backlog item when the work is real but
not being done now; work being done now needs no item. Anything smaller just
happens.

## The loop

```text
intent → Decision (proposed) → review → Decision (accepted)
                                              ↓
   Design updated ← PR merged ← execute ← Plan written
                                Todo cached
   Plan and Todo deleted
```

- **Decision (proposed)** — written when a change crosses a threshold above;
  committed with `decision: propose <id>`.
- **Decision (accepted)** — the spec is frozen after review; committed with
  `decision: accept <id>`.
- **Plan written** — the accepted decision's exact steps, for handoff or a
  cold restart; not a separate commit event of its own.
- **execute** — the Plan's steps happen, and the agent's own list is cached
  in `TODO.md` and committed with `todo: sync` at each checkpoint.
- **PR merged / Design updated** — the living Design doc is updated to match
  reality; `PLAN.md` is deleted by `plan: done` and `TODO.md` by
  `todo: clear`, both before merge.

## Artifact Templates

Load `references/artifact-templates.md` for the exact schemas and templates for Backlog, Decisions (ADRs), Plans, Todo, and Changelog artifacts.

## Commit events

Lifecycle transitions are commits with Conventional Commits types, so hooks,
dashboards, and chat notifications can key off `git log` without parsing
files.

A repo's own vocabulary lives in `EVENTS.md` (graduated: `docs/events.md`)
when it has one — read it before writing an event commit, because a repo may
announce types beyond the ones below. `EVENTS.md` is a proposed artifact, not
a settled one: read an existing file, and do not create one unless asked.

```text
decision: draft 2026-02-11-split-the-scheduler
decision: propose 2026-02-11-split-the-scheduler
decision: accept 2026-02-11-split-the-scheduler
decision: reject 2026-02-11-split-the-scheduler
plan: start 2026-02-11-split-the-scheduler
plan: done 2026-02-11-split-the-scheduler
todo: sync
todo: clear
release: v1.2.0
deploy: prod v1.2.0
```

The id is the entire reference; there is no separate title argument, which
also keeps the subject inside the 100-character header limit.

These are ordinary Conventional Commits types, so an adopting repo's
commitlint config must extend `type-enum` with `decision`, `deploy`, `plan`,
`release`, and `todo`:

```js
'type-enum': [
  2,
  'always',
  [
    'build', 'chore', 'ci', 'decision', 'deploy', 'docs', 'feat', 'fix',
    'perf', 'plan', 'refactor', 'release', 'revert', 'style', 'test',
    'todo',
  ],
],
```

`type-enum` is the half that always exists, and it is what rejects a bad
subject, so extend it first when a repo adds an event type; where a repo
writes the prose half down is what `EVENTS.md` is still proposing.

Notifications are doorbells: they say where to look, never what to do. The
commit is the event.

## Graduating to `docs/`

Small repos keep everything as `UPPERCASE.md` at the root, except the per-file
logs — decisions, runbooks, incidents — which live under `docs/` from their
first entry. Move a document to `docs/` when either trigger fires:

1. the root is getting cluttered with top-level files and folders (dotfiles
   don't count — that's where config conventions live), or
2. the document has outgrown a single file: it needs siblings, status, or
   structure (a `ROADMAP.md` that needs per-item status becomes
   `docs/roadmap.md`; a `ROADMAP.md` whose items need real descriptions or
   conflict between concurrent branches decomposes into `docs/backlog/` plus
   a Roadmap that indexes it, per `## Backlog` above).

`PLAN.md` and `TODO.md` never move: neither trigger can fire for a document
that lives on one branch and is deleted rather than grown; there is no
`docs/plan.md` and no `docs/todo.md`.

Graduate in one commit, rewrite inbound links in the same commit. No stub file
at the old path, and no mirror in either direction; renaming a numbered
decision log, above, is the one exception. Update the Charter's `## Artifacts`
table to record the new location, and let a link check in CI catch stale links.

Decomposing a Roadmap into a Backlog is the same one-commit move with one
addition: write one `docs/backlog/<slug>.md` per item first, then rewrite
the Roadmap as the ordered index over them, then update the Charter. No stub
is left at any old anchor inside the Roadmap.

## Adjacent files

An _adjacent file_ is a document a repository is expected to have that this
convention places but does not define — its content belongs to whatever
standard already owns it. `README.md`, the license (written as `LICENSE.md`
by this convention's tooling), and `CITATION.cff` are the root-only case.
`CHANGELOG.md` and `AGENTS.md` are not adjacent files — they are artifacts
this convention defines and binds to the root. `AGENTS.md` is the canonical,
tool-agnostic agent instruction file; a tool that reads a different filename
gets a real root file that imports it with the `[@AGENTS.md](AGENTS.md)` link
idiom — never a copy, never a symlink.

The rest of the ring may live in `.github/`, the repository root, or `docs/` —
GitHub resolves them in that order, first found wins — but only in one of
those places at a time.

| File                 | Content standard              | Locations                 |
| -------------------- | ----------------------------- | ------------------------- |
| `CONTRIBUTING.md`    | this convention               | `.github/`, root, `docs/` |
| `CODE_OF_CONDUCT.md` | Contributor Covenant, or none | `.github/`, root, `docs/` |
| `SECURITY.md`        | none                          | `.github/`, root, `docs/` |
| `SUPPORT.md`         | none                          | `.github/`, root, `docs/` |
| `CODEOWNERS`         | GitHub syntax                 | `.github/`, root, `docs/` |
| `CITATION.cff`       | Citation File Format 1.2.0    | root                      |

An adjacent file never graduates: it keeps its host-recognized name, and a
copy under `docs/` is a placement choice, not a graduation. Record its
location in the Charter's `## Artifacts` section when it isn't the root.

When working in this ring:

- **Never scaffold a license or a code of conduct into a repository without
  asking.** They are legal and community commitments, not boilerplate — a
  human picks the SPDX identifier and the reporting contact.
- **A root copy and a `.github/` copy both existing is a finding, not a
  choice.** Report the duplicate rather than picking one to keep.
- **Write `CONTRIBUTING.md` once a repository has adopted this convention and
  its contributors have nowhere to learn the loop** — the Decision and Plan
  thresholds, the changelog rule, the event vocabulary above.
- Everything else in the table (`SECURITY.md`, `SUPPORT.md`, `CODEOWNERS`,
  `CITATION.cff`) is deferred entirely to its owning standard; this skill adds
  no content rules for them.
