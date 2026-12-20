# Standardize outdated and upgrade

## Issue

This decision extends [2026-12-20-standardize-the-just-task-surface](./2026-12-20-standardize-the-just-task-surface.md).

That record requires an `outdated`/`upgrade` pair in every repo with a `mise.toml` or a language lockfile, but not what the pair covers, so each repo's pair reports and moves a different subset of its dependencies. In `dotfiles`, `deps` installs Homebrew formulae and casks, gh extensions, the omp plugin bun tree, the stable Rust toolchain, and mise tools; `outdated` reports only mise tools, and `upgrade` moves neither gh extensions nor Rust toolchains. Across the fleet, `conventional-docs` has a `Cargo.lock` and `skills` a `uv.lock` that neither recipe covers; `wave-rider` has `outdated` without `upgrade` and covers neither its npm nor its uv tree; `conventional-docs`, `skills`, and `cmux-board` run `bun update --latest` in `upgrade`, a manifest rewrite the `justfile` skill keeps out of `upgrade`; and `wt`, `ness`, `agentic-review`, `ground-control`, and `agent-commits` have no pair. Bumps are committed under `chore`: 153 of the last 400 `dotfiles` commits are `chore: bump <tool> <from> → <to>`, written by `upgrade-mise-tools-commit`.

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- The `justfile` skill (section 3f) is the authority on per-toolchain `outdated` and `upgrade` commands, dry-run symmetry, tolerating the "updates found" exit code, and mise `--local` scoping. This decision does not restate it.
- [2026-12-20-standardize-mise-tool-pins](./2026-12-20-standardize-mise-tool-pins.md) pins every mise tool exactly, so `--bump` is the only way a mise tool moves, and Renovate moves pins by pull request where it is configured.
- `just` aborts a run when a dependency exits non-zero, so a recipe composed of per-source dependencies is only as tolerant as its least tolerant dependency.
- agent-commits has no `chore` type, and `deps` requires a `Bumps:` trailer.

## Argument

Define the pair by what `deps` installs, so `outdated` is a complete, read-only preview of `upgrade`. **Chosen.** `deps` is already the required recipe that enumerates a repo's dependencies; tying the pair to it gives one checkable rule, every source in both recipes, instead of a per-repo judgment.

Leave updates to Renovate and drop the local pair. **Rejected:** Renovate does not see machine-level sources (Homebrew, gh extensions, rustup) and is not yet on every fleet repo.

## Architectural Decision

1. A dependency source is anything `deps` installs, or a tracked lockfile pins, at a version that can move: mise tools, a language lockfile, Homebrew formulae and casks, gh extensions, rustup toolchains, a bun or npm tree. Git hooks, filters, and other configuration `deps` applies are not sources.
2. `outdated`, in the `configuration` group, reports every source that has a newer version available. It writes no tracked file and changes no installed version; refreshing a package index (`brew update`) is allowed. It exits 0 when updates exist.
3. `upgrade`, in the `configuration` group, moves every source `outdated` reports and leaves it installed. `outdated` covers every source `upgrade` moves, including any beyond `deps` (in `dotfiles`, uv tools), so both recipes always cover the same set.
4. Where a source's upgrade command has a dry run, `outdated` runs that dry run of the exact command `upgrade` runs. Otherwise `outdated` compares the installed version with the newest available.
5. Movement follows the manifest. An exactly pinned source, which includes every mise tool, moves with `--bump`; a range-based manifest (`Cargo.toml`, `package.json`, `pyproject.toml`) moves within its ranges; `go.mod` minimum versions count as ranges, so `go get -u ./...` is in bounds. A move that rewrites ranges (`bun update --latest`, `cargo upgrade`) is not part of `upgrade`.
6. `<source>` is the ecosystem token, one of `mise`, `brew`, `gh`, `rustup`, `cargo`, `go`, `uv`, `bun`, `npm`, never a package name; the package goes in the subject, as in `deps(mise): bump aqua:starship/starship 1.28.0 → 1.28.1`. A bump is committed as `deps(<source>): bump <package> <from> → <to>` with a `Bumps: <package> <from> -> <to>` trailer; a commit that moves several packages carries one `Bumps:` line per package. A recipe that commits its own bumps uses this shape. `chore: bump` is retired.
7. `outdated` and `upgrade` are not part of `check` or CI: both depend on the network and on upstream releases, so their result changes without a commit.

## Consequences

For `dotfiles`:

- `outdated` moves from the mise fragment to the root `justfile` and covers mise tools and mise itself, Homebrew, gh extensions, omp plugins, rustup, and uv tools. The mise-only recipe becomes `outdated-mise`, and the `od` alias moves to the root with `outdated`.
- `upgrade` gains gh extensions and rustup toolchains.
- `outdated` tolerates only a source's documented updates-found exit code (`rustup check` exits 100) and fails on any other non-zero exit, so a network or auth failure is never read as "up to date". `brew outdated` and `uv tool list --outdated` exit 0 when updates exist and need no tolerance.
- `upgrade-mise-tools-commit` writes the clause 6 subject and trailer.

Other fleet repos:

| Repo | Change |
| --- | --- |
| `wt`, `ness` | Add the pair over mise and cargo: `-mise outdated --local --bump` and `-cargo update --dry-run`; `mise upgrade --local --bump --yes` and `cargo update`, as `cmt` has. |
| `agentic-review` | Add the pair over mise and Go: `-go list -u -m all`; `go get -u ./... && go mod tidy`. |
| `conventional-docs` | Cover `Cargo.lock` with `-cargo update --dry-run` and `cargo update`; change `bun update --latest` to `bun update`. |
| `skills` | Cover `uv.lock` with `-uv lock --upgrade --dry-run` and `uv lock --upgrade && uv sync`, and add `uv sync` to `deps`; change `bun update --latest` to `bun update`. |
| `cmux-board` | Change `bun update --latest` to `bun update`. |
| `wave-rider` | Give `outdated` `--local` and the `-` prefix, and cover the root and `web/` npm trees and uv; add `upgrade`. |
| `ground-control` | Add the pair over cargo and npm, and mise once its `mise.toml` exists. |
| `agent-commits` | Add the pair over mise. |
| `phatlab` | Add a root `outdated` and `upgrade` that run the `mise` module's `outdated` and `upgrade`. |

`cmt` conforms. `phathub` has no dependency source and needs no pair.

Skill changes owed: the `justfile` skill's section 3f states clauses 1 to 3 and 6, and gains a Bun row (`bun outdated`, `bun update`).

None of these are done by this record.

## Positions

- **`outdated` exits non-zero when anything is stale, as a gate.** Rejected: staleness is not a defect, and a gate that fails on an upstream release with no commit is the flakiness clause 7 rules out.
- **Requiring `outdated-<source>` and `upgrade-<source>` names for per-source recipes.** Rejected: it renames working recipes for no change in behavior; the root names are the contract.
- **Letting `upgrade` rewrite ranges (`--latest`).** Rejected: a manifest rewrite is a breaking-change review, as the `justfile` skill already states.

## References

- [2026-12-20-standardize-the-just-task-surface](./2026-12-20-standardize-the-just-task-surface.md) — the recipe-name contract this extends.
- [2026-12-20-standardize-mise-tool-pins](./2026-12-20-standardize-mise-tool-pins.md) — exact pins and Renovate.
- [2026-12-20-standardize-the-generate-lifecycle](./2026-12-20-standardize-the-generate-lifecycle.md) — the same `deps` commit shape for lockfile moves.
