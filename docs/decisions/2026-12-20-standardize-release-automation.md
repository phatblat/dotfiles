# Standardize release automation

## Issue

The fleet releases four different ways. `wt` and `ness` use a `just release <version>` recipe and a tag-triggered workflow that are near copies of each other. `agentic-review` uses GoReleaser. `conventional-docs` and `skills` use semantic-release. `agent-commits` uses git-cliff and has no CI. `cmt` and `ground-control` have a `release` recipe and no tags. None of the tagged tool repos keeps a `CHANGELOG.md`, and `conventional-docs` has never produced a release because its npm publish step has no token. The fleet and its exception mechanism are defined in [2026-12-20-define-the-repo-fleet-and-its-standards](./2026-12-20-define-the-repo-fleet-and-its-standards.md).

## Status

This is a proposal that is **awaiting review**.

## Assumptions and Constraints

- `dotfiles` installs `ness` with `gh release download` and verifies `SHA256SUMS`, with the version pinned and bumped by Renovate. Asset names and the checksum file are therefore a compatibility surface.
- Conventional Docs defines the `release: vX.Y.Z` commit event and a Keep a Changelog `CHANGELOG.md` whose `[Unreleased]` section the release renames. The `doc release` command that would do this is not built.
- The `recording-changes` and `semantic-versioning` skills cover changelog content and version choice. No skill covers the act of releasing.
- release-plz documents that it does not release binaries. cargo-dist generates its own workflow and asset naming.
- Not every repo releases: an ops repo or an app deployed from `main` has no version to publish.

## Argument

One contract for every repo, with the steps inside it varying by what the repo ships. **Chosen.** The version lands on `main` by pull request and a workflow calls `just release`, which publishes that version once. That works under a ruleset requiring pull requests with no bypass credential, keeps every publishing step in a recipe that can be read and run locally, and leaves room for a binary, a GoReleaser build, a semantic-release package, or an action with floating tags to differ only in the recipe body.

## Architectural Decision

1. Every repo that releases has a `just release` recipe and a `.github/workflows/release.yml` whose publishing job ends in `just release`. No publishing step lives in the workflow. The `release` skill holds the contract and the recipe bodies.
2. `just release` takes no arguments and is idempotent: it publishes the manifest version when `origin` has no `v<version>` tag and does nothing otherwise. The workflow runs on push to `main` and on `workflow_dispatch`.
3. A **tool** repo's version lands by pull request: `just release-prepare <version>` sets the manifest version, renames `[Unreleased]` in `CHANGELOG.md`, runs `just check`, and commits `release: v<version>`. `just release` creates the tag and the GitHub release with `<name>-<version>-<target>.tar.gz` archives and `SHA256SUMS`.
4. A **package** repo's version also lands by pull request: `just release-prepare` takes the version semantic-release computes, sets the manifest version, renames `[Unreleased]`, and commits `release: v<version>`. Its `just release` runs semantic-release tag-only, with no commit back to `main`: it fails when semantic-release's next version differs from the manifest, and otherwise creates the tag and the GitHub release. It publishes to npm only when something consumes it from npm.
5. Every repo that has ever tagged a release keeps `CHANGELOG.md` in Keep a Changelog form.
6. **app** and **ops** repos do not version or tag. An app that deploys announces it with `deploy:` commits.
7. Exceptions at acceptance:
   - `agentic-review` keeps GoReleaser inside `just release`, which produces checksums and is the idiomatic Go path. It is also a GitHub Action, so its recipe moves the floating major and minor tags.
   - `wave-rider` keeps its own `release.yml` and `promote.yml`, which build and promote container images.

## Consequences

Divergent repos and the change each needs:

| Repo | Change |
| --- | --- |
| `wt`, `ness` | Add `CHANGELOG.md`; split today's `release <version>` recipe into `release-prepare` and an argument-free `release`; move packaging, checksums, and `gh release create` from `release.yml` into recipes; change the trigger from tag push to push on `main`. Asset names and `SHA256SUMS` must not change. |
| `cmt` | Adopt the tool release recipe and workflow, or drop its unused `release` recipe until it ships. |
| `agentic-review` | Add `CHANGELOG.md`; align `just release` and `release.yml` with clauses 1 and 2. |
| `conventional-docs` | Decide whether npm is a consumed channel; if not, remove `@semantic-release/npm`, which unblocks the first release. Drop `@semantic-release/git` and `semantic-release-unreleased.mjs`, and move the changelog rename into `release-prepare`. Attach `doc` binaries from its `just release`. |
| `skills` | Drop `@semantic-release/git`, `@semantic-release/changelog`, and `semantic-release-changes.mjs`, and move the changelog rename and manifest bumps into `release-prepare`; same npm question. |
| `agent-commits` | Add CI and move from git-cliff to semantic-release, or record git-cliff as an exception if the repo exists to demonstrate both consumers. |
| `ground-control` | Drop the `release` recipe or reclassify the repo as a tool. |

Other work:

- `ness_version` in this repository is pinned and bumped by Renovate; the first `ness` release under the new contract is the compatibility test.
- semantic-release's commit-back to `main` would need a ruleset bypass actor in every package repo that requires pull requests. Tag-only publishing (clause 4) removes that need; a package repo that keeps commit-back records it as an exception.

Skill changes owed:

- The `release` skill holds the contract, the tested Rust recipes and workflow, and the GoReleaser, semantic-release, and GitHub Action variants. `recording-changes` and `semantic-versioning` stop where it starts.
- `new-project` writes `CHANGELOG.md` and points at the `release` skill for projects that ship versions.

## Positions

- **release-plz for Rust tools.** Rejected: it targets crates.io publishing and leaves binary assets to another tool.
- **cargo-dist.** Rejected: it would replace a working workflow with a generated one and change the asset layout that `ness` installation pins.
- **semantic-release for tools.** Rejected: a tool's version is chosen deliberately, and every merge to `main` would otherwise trigger a multi-platform build.
- **Tag push as the trigger, with the version commit and tag made locally.** Rejected: it is today's `wt` and `ness` shape, it needs a direct push to `main`, and it splits the release between a local recipe and workflow steps no recipe can reproduce.
- **Manual dispatch with a version input, with the workflow committing the bump.** Rejected: it needs a ruleset-bypass credential in every repo that requires pull requests.
- **One reusable release workflow shared across repos.** Rejected: once the steps are recipes, the remaining workflow is a short skeleton, and a cross-repo call would add a dependency to every release.

## References

- [2026-12-20-define-the-repo-fleet-and-its-standards](./2026-12-20-define-the-repo-fleet-and-its-standards.md) — fleet membership, classes, exceptions.
- [2026-10-12-extract-ness-to-its-own-repository](./2026-10-12-extract-ness-to-its-own-repository.md) — how `ness` releases are consumed here.
- [release-plz: releasing binaries](https://release-plz.dev/docs/extra/releasing-binaries) — why it does not build release assets.
