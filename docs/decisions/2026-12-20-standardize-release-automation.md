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

One mechanism per class, chosen from what already works. **Chosen.** A tool release is a human deciding a version, so a recipe plus a tag workflow fits; a package release is a consequence of merging, so semantic-release fits. Forcing one mechanism on both would break one of them.

## Architectural Decision

1. A **tool** repo releases with `just release <version>`: the recipe checks the tree and tag state, sets the manifest version, renames `[Unreleased]` in `CHANGELOG.md`, runs `just check`, commits `release: v<version>`, tags `v<version>`, and pushes branch and tag atomically.
2. The tag triggers `release.yml`, which builds each target, packages `<name>-<version>-<target>.tar.gz` with the license, writes `SHA256SUMS`, and creates the GitHub release.
3. The build-package-checksum-publish body is one reusable workflow published from a public fleet repository; each tool's `release.yml` calls it, pinned by SHA, with its binary name and target matrix.
4. A **package** repo releases with semantic-release on merge to `main`, producing the `release: v<version>` commit, the tag, and a GitHub release. It publishes to npm only when something consumes it from npm.
5. Every repo that has ever tagged a release keeps `CHANGELOG.md` in Keep a Changelog form.
6. **app** and **ops** repos do not version or tag. An app that deploys announces it with `deploy:` commits.
7. Exceptions at acceptance:
   - `agentic-review` keeps GoReleaser, which produces checksums and is the idiomatic Go path; it still follows clauses 1 and 5.
   - `wave-rider` keeps its own `release.yml` and `promote.yml`, which build and promote container images.

## Consequences

Divergent repos and the change each needs:

| Repo | Change |
| --- | --- |
| `wt`, `ness` | Add `CHANGELOG.md`; change the version commit from `build: set version <version>` to `release: v<version>` including the changelog rename; replace the duplicated workflow body with a call to the reusable workflow. Asset names and `SHA256SUMS` must not change. |
| `cmt` | Adopt the tool release recipe and workflow, or drop its unused `release` recipe until it ships. |
| `agentic-review` | Add `CHANGELOG.md`; align `just release` with clause 1. |
| `conventional-docs` | Decide whether npm is a consumed channel; if not, remove `@semantic-release/npm`, which unblocks the first release. Attach `doc` binaries through the reusable workflow. |
| `skills` | Confirm its semantic-release run publishes; same npm question. |
| `agent-commits` | Add CI and move from git-cliff to semantic-release, or record git-cliff as an exception if the repo exists to demonstrate both consumers. |
| `ground-control` | Drop the `release` recipe or reclassify the repo as a tool. |

Other work:

- Extract the reusable release workflow from `wt`'s `release.yml`. Its home repository has to be public so public callers can use it.
- `ness_version` in this repository is pinned and bumped by Renovate; the first `ness` release through the reusable workflow is the compatibility test.

Skill changes owed:

- A `release` skill is missing: when to cut one, the recipe to run, and how to watch the workflow. `recording-changes` and `semantic-versioning` stop short of it.
- `new-project`: for the Rust and Go stacks, offer the tool release recipe, `CHANGELOG.md`, and the calling `release.yml`.

## Positions

- **release-plz for Rust tools.** Rejected: it targets crates.io publishing and leaves binary assets to another tool.
- **cargo-dist.** Rejected: it would replace a working workflow with a generated one and change the asset layout that `ness` installation pins.
- **semantic-release for tools.** Rejected: a tool's version is chosen deliberately, and every merge to `main` would otherwise trigger a multi-platform build.

## References

- [2026-12-20-define-the-repo-fleet-and-its-standards](./2026-12-20-define-the-repo-fleet-and-its-standards.md) — fleet membership, classes, exceptions.
- [2026-10-12-extract-ness-to-its-own-repository](./2026-10-12-extract-ness-to-its-own-repository.md) — how `ness` releases are consumed here.
- [release-plz: releasing binaries](https://release-plz.dev/docs/extra/releasing-binaries) — why it does not build release assets.
