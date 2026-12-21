# Conventional Docs Artifact Templates

## Backlog

A Backlog item is one file per work item, `docs/backlog/<slug>.md`, with no
small-repo form: a repository either has no Backlog or has the directory. Its
id is a kebab-case slug of the title — never a number or a date, both of
which race the same way an allocated decision number once did. The slug may
change while the item exists; two items whose slugs collide are the same
item and must be merged into one file.

Use exactly this skeleton:

```markdown
# <Title>

## Problem

<What is wrong or missing, and who it costs. For a bug: what happens, what
should happen, and how to reproduce it.>

## Outcome

<What is observably true when this is done.>

## Notes

<Optional, last: evidence, links, a related decision, a suggested direction
the decision record is free to overrule.>
```

No status, priority, assignment, claim, or date field: presence in
`docs/backlog/` is the item's open state, order is the Roadmap's, and dates
are `git log`'s.

Once a repository has a Backlog, the Roadmap stops describing work and
starts indexing it: an ordered list of links, never a restated body. A
decision record must never link to a Backlog item — the item is deleted at
implementation and the link would go stale — but a Backlog item may link to
a decision. An item is deleted by the change that implements it, together
with its Roadmap line, in the same pull request; an item that will not be
implemented is deleted rather than kept.

### Before starting an item

A Backlog item never records who is working on it. A branch that implements
one should end with the item's slug — any prefix (`feat/`, `fix/`, an author
or agent name) is fine — so concurrent work is found by suffix match before
you start, and your own claim is visible the moment you push:

```bash
git ls-remote --heads origin '*<slug>'   # a hit means someone is on it
git switch -c <prefix>/<slug> && git push -u origin HEAD
```

This is detection, not arbitration: a hit means look before you start, not
that the item is locked. Push before doing the work, not after, so the next
agent who checks sees it too.

### Listing and filing items with just

To list and file Backlog items with `just backlog` in a project, install the
bundled `backlog.just` module and `backlog.py` script as described in
`references/backlog-just.md`.

## Decisions

A decision record is always its own file, `docs/decisions/YYYY-MM-DD-slug.md`.
There is no single-file form and no graduation step.

The id is `YYYY-MM-DD-slug` — the date the record was written plus a kebab-case
slug of its title — and it is the filename without `.md`. It is fixed at
creation: never re-date, renumber, or rename a record, not when its status
changes and not when a later decision supersedes it. Several decisions may
share a date; their slugs tell them apart. Never add a counter or suffix, and
never renumber to settle a merge.

`docs/decisions/` is canonical, and MADR already defaults to this path. A root
`.adr-dir` file containing `docs/decisions` points location-only ADR tooling
(`adr list`, `adr generate`) at it. Do not use `adr new`: it allocates the next
sequential number.

### Structure

Use exactly this skeleton, H2 sections in this order:

```markdown
# <Decision title>

## Issue

<The problem requiring a decision, with links to the motivating issue and PRs.
If this decision extends another, the first sentence is `This decision extends
[YYYY-MM-DD-slug](./YYYY-MM-DD-slug.md).` and nothing from that decision is
restated.>

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- <Facts bounding the choice: environment, compatibility guarantees, prior
  decisions. For a change to a public surface, state the compatibility
  guarantee it has to keep here.>

## Argument

<Why the chosen direction beats the alternatives. Name any alternative that
shapes the choice, with its verdict (**Chosen.** / **Rejected.**), and reserve
full reasoning for Positions. `N/A` is acceptable when the constraints make the
decision self-evident.>

## Architectural Decision

<The decision itself, as numbered clauses a reviewer can point at. Include code
or YAML only where it pins down a contract — a field name, a struct variant,
one representative manifest — never to reproduce the implementation.>

## Positions

<Alternatives considered and rejected, each with its reason, or `N/A`.>
```

Optional sections, in position:

- `## Consequences` — after Architectural Decision, before Positions: rollout
  order, breaking changes, migration burden, follow-up documentation owed.
- `## References` — after Positions: bulleted links with `—` descriptions
  (tracking issue, implementation PRs, related decisions, external specs).
- `## Errata` — last, after References: append-only corrections and
  supersession pointers, added only once the record is frozen.

H3 subsections are permitted inside Argument, Architectural Decision, and
Positions when they improve skimmability.

### Status lifecycle

A record has four states and moves through them in one direction:
**draft → proposed → accepted | rejected**. Each transition is a commit, and
`## Status` carries exactly one line:

- **draft** (`decision: draft <id>`) — `This is a **draft**; it is not ready
for review.` The record exists and is being written; it is not the spec, and
  nothing may be planned against it. The state is optional — a record written
  in one sitting is proposed directly — but it is the only honest status for a
  record committed before it is ready to be read.
- **proposed** (`decision: propose <id>`) — `This is a proposal that is
**awaiting review**.` It is the spec.
- **accepted** (`decision: accept <id>`) — `This is a proposal that is
**accepted**.`
- **rejected** (`decision: reject <id>`) — `This proposal was **rejected**.`
  A rejected record stays in the log: it says what was considered and why it
  was refused.

`accept` and `reject` end review, and that commit is the last write to the
record's body. A record carries no dates: its date is its id, and every other
date it could carry is a commit date `git log` already holds. There is no
`implemented`, `superseded`, or `deprecated` status — what shipped is
`CHANGELOG.md`'s question, and `plan: done <id>` already announces that an
accepted decision's work is finished.

### Errata

A frozen record is corrected by appending to `## Errata`, its last section,
one dated line per entry, newest last:

```markdown
## Errata

- 2026-03-04: The second clause named `--strict`; the flag shipped as
  `--pedantic`. The decision is unchanged.
```

Exactly two kinds of entry are admissible: a correction of fact or expression
that leaves the decision itself unchanged, and a pointer to a record that
supersedes or extends this one. Anything that changes the decision is a new
decision. Never edit an existing erratum, and never edit the body above the
heading.

Supersession is stated twice — in the superseding record's Issue, and as an
erratum on the superseded record. Neither record's status changes.

### Cross-linking decisions

An extension decision opens Issue with `This decision extends
[YYYY-MM-DD-slug](./YYYY-MM-DD-slug.md).` In the same PR, give the extended
record its reciprocal link: a draft or proposed record is edited in place,
adding `This decision is extended by
[YYYY-MM-DD-slug](./YYYY-MM-DD-slug.md).` under its Issue heading, while a
frozen record receives an erratum instead. Reference decisions from prose as
`[YYYY-MM-DD-slug](./YYYY-MM-DD-slug.md)`, with relative links.

### Keep it brief

- Record the decision and its rationale only. Implementation diaries, debugging
  history, delivery staging, and local setup notes belong in PR descriptions,
  not the durable record.
- Link another decision's content; never copy it.
- One decision per file when the parts can land independently.

### Adopting in a repo with a numbered log

1. Rename each `NNNN-slug.md` to `YYYY-MM-DD-slug.md`, taking the date from the
   record's published date, or from the date the file was added when it has
   none: `git log --diff-filter=A --format=%ad --date=short -1 -- <file>`.
2. Rewrite inbound links in the same commit.
3. Leave a redirect at each old filename — the one place this convention keeps
   a file at an old path, because citations of the old id outside the repo
   cannot be rewritten by the rename:

   ```markdown
   # Moved

   Moved to [@2026-02-11-split-the-scheduler.md](2026-02-11-split-the-scheduler.md).
   ```

   Stubs are redirects, never content, and they stay. Never a symlink.

A repo on the single-file `DECISIONS.md` form splits it in one commit: one
`docs/decisions/YYYY-MM-DD-slug.md` per entry, dated from the entry's own date,
inbound links rewritten, and `DECISIONS.md` deleted with no stub at the old
path — the file was never an id anyone cited.

## Plans

A Plan implements exactly one accepted decision, is committed on the branch
for backup and handoff, and is deleted in the branch before merge.

```markdown
# Plan: YYYY-MM-DD-slug

Decision: <link or path to the accepted decision>

## Steps

- [ ] First step
- [ ] Second step

## Verification

The commands or checks that prove the work is done.

## Status

Where this branch left off, for whoever picks it up next.
```

## Todo

`TODO.md` at the repository root is a cache of the list the agent is already
keeping, never a source and never a backlog; write it whenever tracking a
list at all, refresh it as the list changes, and commit it at each checkpoint
with `todo: sync`; there is no threshold, so a change too small for a Plan
still gets a Todo when the agent is tracking steps for it.

```markdown
# Todo

- Session: <agent session id, or the agent's name when it has none>
- Synced: <YYYY-MM-DDTHH:MM:SSZ>
- Plan: `PLAN.md` — or `none` when the change needs no Plan

## Steps

- [x] A finished step
- [ ] The step in progress
- [ ] A step not started

## Notes

What the list cannot carry: a blocked step, a command that failed, a choice
made mid-flight. Omit this section when there is nothing to say.
```

- Refresh `Synced` on every write, so a reader can tell the cache from the
  session that is gone.
- The file belongs to the branch, not the session: a later session on the
  same branch reads it and takes it over.
- Delete it before merge, in a `todo: clear` commit of its own.
- The single-artifact rule for `todo:` and `plan:` commits and its net-zero
  consequence applies here too: never fold the cache into a commit that
  carries work.
- `TODO.md` passes the same markdown gates as every other file, so keep the
  skeleton's shape: `-` bullets, a blank line around every list and heading.
- A repo whose existing `TODO.md` is a single durable file has a Roadmap
  under the wrong name and renames it to `ROADMAP.md` when adopting; where
  it is a directory of per-item files, it is a Backlog and moves to
  `docs/backlog/`.

## Changelog

`CHANGELOG.md` at the repository root answers both what shipped and what will
ship next. It follows
[Keep a Changelog 2.0.0](https://keepachangelog.com/en/2.0.0/): a `# Changelog`
heading with the fixed preamble, `## [Unreleased]` at the top, released
versions as `## [x.y.z] - YYYY-MM-DD` newest first, the six categories —
`Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security` — as `###`
subsections, `**Breaking:**` markers inside the type they belong to, and
reference-style links at the bottom resolving each version to a compare diff.

Add a notable user-facing change to `## [Unreleased]` in the same commit or PR
as the change:

```markdown
## [Unreleased]

### Added

- Support for custom output formats.
```

- Notable is a judgment: no check requires a changelog edit, and a change no
  user would notice gets no line.
- Never hand-edit a released section, and never hand-bump a version heading or
  a version field. The `release:` event renames `[Unreleased]` to the new
  version in both the heading and its reference link, and opens a fresh empty
  `[Unreleased]`.
- Resolve a conflict in `[Unreleased]` by keeping both lines; order within a
  category carries no meaning.
- A line may cite the decision id it came from — a portable reference (a path
  in the repo, not one host's number), which is the form Keep a Changelog
  recommends over a bare `(#1234)`.

