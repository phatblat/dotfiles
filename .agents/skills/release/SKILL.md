---
name: release
description: "Use when cutting a release, publishing a version, tagging, or adding or reviewing release automation (a `release` just recipe, `.github/workflows/release.yml`) in a repository. Covers the fixed release contract and the per-repo steps that vary: binaries, GoReleaser, semantic-release packages, and GitHub Actions with floating major tags."
---

# Release

Every repository that ships versions releases through the same contract: the version lands on `main` by pull request, and a workflow calls `just release`, which publishes that version once. What `just release` does inside is the only part that differs between repositories.

## The contract

These hold in every repository, whatever it ships:

1. **The manifest is the version of record.** The version is whatever the package manifest says on `main` (`Cargo.toml`, `package.json`, or a `VERSION` file where the stack has no manifest version). A tag is `v<version>`.
2. **The version lands by pull request.** `just release-prepare <version>` sets the manifest version, cuts `CHANGELOG.md`, runs `just check`, and commits `release: v<version>` on the current branch. Nothing pushes to `main` directly, so a branch ruleset that requires pull requests needs no bypass.
3. **`just release` takes no arguments and is idempotent.** It publishes the manifest version when `origin` has no `v<version>` tag, and prints a message and exits 0 when it does. Running it twice, or on a push that did not change the version, does nothing.
4. **`just release-pending`** prints the manifest version when it is unreleased and prints nothing when it is released. `just release` and the workflow both decide with it.
5. **`.github/workflows/release.yml` calls the recipe.** It runs on push to `main` and on `workflow_dispatch`, and its publishing job ends in `just release`. No publishing logic lives in the workflow: tagging, release notes, asset upload, and any extra tag moves are in the recipe.
6. **Release notes are the changelog section.** `just release` publishes the body of `## [<version>]` from `CHANGELOG.md`.
7. **The tag is created by `just release`, in CI.** Never tag by hand and never push a tag to trigger a release.

Recipes live in a `release` group, after `tests`.

## When not to use

- A repository that deploys from `main` and never versions (an app or an ops repo). It announces deploys with `deploy:` commits and has no `release` recipe.
- Choosing the version number: use the `semantic-versioning` skill. Writing changelog entries: use the `recording-changes` skill. This skill starts once both are settled.

## Cutting a release

1. Confirm `## [Unreleased]` in `CHANGELOG.md` says what is shipping, and pick the version.
2. Work on a branch that is not `main`, named `release/v<version>`. Create it the way the repository's worktree convention says.
3. Run `just release-prepare <version>`. It refuses when the tree is dirty, the version is malformed, the tag already exists on `origin`, or the changelog already has that section. It leaves one commit, `release: v<version>`.
4. Push the branch and open a pull request. Do not add other changes to it.
5. After merge, the workflow runs. Watch it with `gh run watch`, then confirm with `gh release view v<version>`.
6. If the workflow failed after the version merged, check whether the tag exists: `git ls-remote --tags origin "refs/tags/v<version>"`. When it does not, fix the cause and re-run the workflow from `workflow_dispatch`; `just release` picks up the same pending version. When it does, `release-pending` reports nothing and a re-run does nothing, so follow the "Partial publish" recovery in the variant's reference. Never bump the version to retry.

Run `just release` locally only when the workflow cannot run. It publishes for real.

## Adding release automation to a repository

1. Pick the variant from the table below and read its reference.
2. Make sure the prerequisites exist: a `CHANGELOG.md` in Keep a Changelog form with `## [Unreleased]`, and `just check`.
3. Add the recipes to the `justfile` in a `release` group, following the `justfile` skill for layout. Add `dist/` to `.gitignore` and to `clean` when the variant builds assets.
4. Add `.github/workflows/release.yml`. Pin every action by commit SHA, resolved when you write the file, never copied from a reference.
5. Verify before committing: `just --fmt --check`, `actionlint .github/workflows/release.yml`, and `just release-pending` (it must print the manifest version in a repository that has not tagged it).
6. List the recipes under Commands in `AGENTS.md`.

| Ships | `just release` does | Reference |
| --- | --- | --- |
| A Rust binary for several targets | Checksums the packaged archives, creates the tag and GitHub release with the changelog section, uploads archives and `SHA256SUMS` | `references/rust-tool.md` |
| A Go binary via GoReleaser | Pushes the tag, runs `goreleaser release` with the changelog section as notes | `references/variants.md` |
| A skill or library package on semantic-release | Checks semantic-release's computed version against the manifest, then runs it tag-only (no commit back to `main`) | `references/variants.md` |
| A GitHub Action | Publishes, then moves the floating `v<major>` and `v<major>.<minor>` tags | `references/variants.md` |

A repository that fits none of these still follows the contract: write `release-pending` and `release` for what it ships, and keep the workflow's last step `just release`.

## Common mistakes

- Putting `gh release create` or a tag push in the workflow instead of the recipe. The workflow then cannot be reproduced locally and differs per repository.
- Giving `just release` a version argument. The version comes from the manifest; an argument reintroduces the direct push to `main`.
- Treating "tag lookup failed" as "not released". `release-pending` must fail when it cannot reach `origin`, or a network error publishes a duplicate.
- Renaming assets or dropping `SHA256SUMS` when moving a repository onto this contract. Installers pin those names.
- Squashing the release pull request into a commit with a different subject. Keep `release: v<version>` as the subject on `main`.
- Bundling feature work into the release pull request.
