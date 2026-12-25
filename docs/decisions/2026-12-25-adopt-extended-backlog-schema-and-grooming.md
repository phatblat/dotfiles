# Adopt extended Backlog schema and grooming runbook

## Issue

This decision extends [2026-09-07-adopt-conventional-docs](./2026-09-07-adopt-conventional-docs.md).

This repository uses `docs/backlog/<slug>.md` for queued work and has vendored the `groom-backlog` trigger skill from `phatblat/conventional-docs`, which delegates to `docs/runbooks/backlog-grooming.md`. Under the bare Backlog skeleton, items carry no priority, size, dependency, or decision-gate metadata, `just backlog` prints only an alphabetical list of slugs, and no grooming runbook exists in `docs/runbooks/`. Without structured header metadata and an adapted runbook, grooming sessions cannot prioritize, validate dependencies, separate owner-only actions from agent-ready work, or select the next ready item deterministically.

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- Upstream proposal `phatblat/conventional-docs#18` (`2026-12-25-extend-backlog-items-with-header-metadata`) proposes this exact opt-in header schema for Conventional Docs.
- `dotfiles` keeps `docs/charter.md` as its authoritative Artifacts map, has no single `docs/design.md`, cuts no releases (`CHANGELOG.md` unused), and currently omits `docs/roadmap.md`.
- `scripts/backlog.py` must stay stdlib-only Python 3.11+, pass `basedpyright` (`just typecheck-python`) and `ruff` (`just lint`), and preserve strict ASCII slugification and the missing-directory guard.
- `[control_plane]` files in `.config/ness/policy.toml` and generated roots in `.agents/harness/generated-paths.json` remain off-limits to direct agent edits during grooming.

## Argument

Adopting the opt-in extended Backlog header schema (`Priority:`, optional `Size:`, `After:`, `Decision:`) alongside an adapted `docs/runbooks/backlog-grooming.md` is **chosen** over keeping the bare skeleton or creating an item-indexed `docs/roadmap.md`.

- **Extended header metadata on each Backlog item + adapted grooming runbook. Chosen.** Matches upstream proposal `phatblat/conventional-docs#18` and `wave-rider`'s proven grooming loop, keeps reprioritization and completion single-file edits, and gives `just backlog` validation and readiness reporting.
- **Keep the bare skeleton and index items in `docs/roadmap.md`. Rejected.** Every PR adding, reprioritizing, or completing an item would conflict on `docs/roadmap.md`, and the grooming runbook would lack machine-checkable dependencies and decision gates.
- **Copy `wave-rider`'s grooming runbook verbatim. Rejected.** `wave-rider`'s runbook assumes nightly batch budgets (`docs/batch_log.md`), Linear `WR-` imports, `docs/design.md`, and live trading safety switches that do not exist in `dotfiles`.

## Architectural Decision

1. **Backlog item header metadata.** Every item in `docs/backlog/<slug>.md` carries `Priority: <level>` directly beneath `# <Title>`, where `<level>` is one of `Urgent`, `High`, `Medium`, `Low`, or `Unprioritized`. Optional header lines between `# <Title>` and `## Problem`, in any order, are `Size: S|M|L` (1, 2, or 6 points), `After: <slug>, ...` (comma-separated open item slugs, indented continuation lines permitted), and `Decision: none` or `Decision: [<id>](../decisions/<id>.md)`. Any other non-blank header line is a validation error. `After:` and `Decision:` require a `Size:` line.
2. **Tooling (`scripts/backlog.py` and `.config/just/backlog.just`).** `just backlog [priority]` groups items by priority (`Urgent` first, invalid last), displays derived states (`ready`, `waits on <n>`, `needs decision`, `decision <status>`, `invalid: <reason>`), and prints a sized/ready point summary when any item is sized. `just backlog new "<title>" [priority] [size]` defaults to `Unprioritized`. `just backlog next <points> [skip...]` validates all items and prints `<slug> <Size> <points>` for the first ready item fitting the budget, or `none`.
3. **Conformance test.** `tests/test_backlog.py` asserts that every open item in `docs/backlog/` has a valid `Priority:` line and zero header/dependency/decision-link problems.
4. **Grooming runbook.** `docs/runbooks/backlog-grooming.md` adapts the owner-led grooming procedure for `dotfiles`: worktrees via `wt`, `dotfiles`-specific gates (`just lint`, `just typecheck-python`, `bats tests/python-scripts.bats`, `just home-spec-check`, `just backlog`), `[control_plane]` and generated-root guardrails, and owner-only action splitting.
5. **Charter and AGENTS updates.** `docs/charter.md` records `docs/runbooks/` as in use and notes the extended Backlog header schema; `AGENTS.md` documents the updated `just backlog` commands and grooming runbook.

## Consequences

- Existing items in `docs/backlog/` receive `Priority: Unprioritized` initially so conformance tests pass without pre-deciding priorities before the owner grooms them.
- `docs/roadmap.md` remains unused; if added later, it lists themes only and never links Backlog items.
- When `phatblat/conventional-docs#18` is accepted and updates the bundled `skills/conventional-docs/backlog.py`, `dotfiles` can re-sync against the upstream implementation.

## Positions

- **Keep bare Backlog items and a simplified grooming runbook without `Priority:`/`Size:`/`After:`/`Decision:`.** _Rejected._ Drops dependency tracking, priority-inversion detection, and owner-only split tracking that make grooming actionable.
- **Add a `docs/batch_log.md` and nightly budget.** _Rejected._ `dotfiles` does not run unattended nightly batches.

## References

- [2026-09-07-adopt-conventional-docs](./2026-09-07-adopt-conventional-docs.md) — base Conventional Docs adoption record this decision extends.
- [phatblat/conventional-docs#18](https://github.com/phatblat/conventional-docs/pull/18) — upstream Conventional Docs proposal for the extended Backlog header schema.
- [docs/runbooks/backlog-grooming.md](../runbooks/backlog-grooming.md) — adapted owner-led grooming procedure.
